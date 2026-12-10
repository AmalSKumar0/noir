"""Concurrency-safe execution budget manager with atomic reservations."""

from dataclasses import dataclass
from datetime import timedelta
from typing import Optional

from django.db import transaction
from django.utils import timezone

from .lifecycle import record_campaign_event, transition_campaign
from .models import ActiveFaultLease, CampaignRunner, CampaignTestItem, ExecutionAttempt, TestingCampaign


class BudgetExhaustedError(Exception):
    """Raised when campaign, test, or concurrency budget prevents dispatch."""

    def __init__(self, code: str, detail: str):
        self.code = code
        super().__init__(detail)


@dataclass
class BudgetReservation:
    attempt: ExecutionAttempt
    fault_lease: Optional[ActiveFaultLease]


class ExecutionBudgetManager:
    """Atomically reserves campaign/test attempt budgets, concurrency slots, and leases."""

    def reserve_attempt(
        self,
        campaign_id: int,
        item_id: int,
        runner: Optional[CampaignRunner] = None,
        runner_identifier: str = "",
        lease_seconds: Optional[int] = None,
        is_infra_retry: bool = False,
        retry_attempt_number: Optional[int] = None,
    ) -> BudgetReservation:
        now = timezone.now()
        with transaction.atomic():
            campaign = TestingCampaign.objects.select_for_update().get(pk=campaign_id)
            item = CampaignTestItem.objects.select_for_update().get(pk=item_id, campaign=campaign)

            if campaign.status != TestingCampaign.Status.RUNNING:
                raise BudgetExhaustedError("campaign_not_running", f"Campaign is '{campaign.status}', not RUNNING.")
            if campaign.emergency_stopped:
                raise BudgetExhaustedError("emergency_stopped", "Campaign emergency stop is active.")
            if campaign.deadline_at and now >= campaign.deadline_at:
                raise BudgetExhaustedError("campaign_timed_out", "Campaign wall-clock deadline reached.")

            active_count = ExecutionAttempt.objects.filter(
                campaign=campaign,
                status__in=[
                    ExecutionAttempt.Status.LEASED,
                    ExecutionAttempt.Status.ACKNOWLEDGED,
                    ExecutionAttempt.Status.RUNNING,
                ],
            ).count()
            if active_count >= campaign.max_concurrency:
                raise BudgetExhaustedError(
                    "concurrency_limit_reached",
                    f"Campaign concurrency limit reached ({active_count}/{campaign.max_concurrency}).",
                )

            if campaign.attempts_reserved >= campaign.max_total_attempts:
                raise BudgetExhaustedError(
                    "campaign_budget_exhausted",
                    f"Total campaign attempt budget exhausted ({campaign.attempts_reserved}/{campaign.max_total_attempts}).",
                )

            effective_test_cap = min(item.max_attempts, campaign.max_attempts_per_test)
            if is_infra_retry:
                if campaign.infra_retries_count >= campaign.max_infra_retries:
                    raise BudgetExhaustedError(
                        "infra_retry_budget_exhausted",
                        f"Infrastructure retry limit reached ({campaign.infra_retries_count}/{campaign.max_infra_retries}).",
                    )
                attempt_number = retry_attempt_number or max(1, item.attempts_reserved)
                existing_retries = ExecutionAttempt.objects.filter(
                    campaign=campaign,
                    item=item,
                    attempt_number=attempt_number,
                ).count()
                infra_retry_number = existing_retries
                campaign.infra_retries_count += 1
            else:
                if item.attempts_reserved >= effective_test_cap:
                    raise BudgetExhaustedError(
                        "test_budget_exhausted",
                        f"Test attempt budget exhausted ({item.attempts_reserved}/{effective_test_cap}).",
                    )
                item.attempts_reserved += 1
                attempt_number = item.attempts_reserved
                infra_retry_number = 0

            campaign.attempts_reserved += 1
            item.status = CampaignTestItem.ItemStatus.RUNNING
            campaign.save(update_fields=["attempts_reserved", "infra_retries_count", "updated_at"])
            item.save(update_fields=["attempts_reserved", "status"])

            effective_lease = min(
                lease_seconds or (campaign.execution_timeout_seconds + 30),
                campaign.execution_timeout_seconds + 60,
            )
            fault_cfg = item.fault_config or campaign.approved_fault_config or {}
            attempt = ExecutionAttempt.objects.create(
                campaign=campaign,
                item=item,
                project=campaign.project,
                runner=runner,
                runner_identifier=runner_identifier or (runner.runner_uid if runner else ""),
                test_id=item.test_id,
                test_revision=item.pinned_revision,
                attempt_number=attempt_number,
                infra_retry_number=infra_retry_number,
                lease_expires_at=now + timedelta(seconds=effective_lease),
                commit_sha=campaign.commit_sha,
                environment=campaign.environment,
                fault_config=fault_cfg,
                strategy=campaign.strategy,
                status=ExecutionAttempt.Status.LEASED,
                safety_status="safe",
                cleanup_status="pending" if fault_cfg else "not_needed",
            )

            fault_lease = None
            if fault_cfg and fault_cfg.get("fault_type") and fault_cfg.get("target"):
                duration_s = int((fault_cfg.get("parameters") or {}).get("duration") or 15)
                fault_lease = ActiveFaultLease.objects.create(
                    campaign=campaign,
                    attempt=attempt,
                    project=campaign.project,
                    fault_type=fault_cfg["fault_type"],
                    target=fault_cfg["target"],
                    parameters=dict(fault_cfg.get("parameters") or {}),
                    status=ActiveFaultLease.Status.ACTIVE,
                    expires_at=now + timedelta(seconds=duration_s + 30),
                )
                if campaign.cleanup_status == TestingCampaign.CleanupStatus.NOT_NEEDED:
                    campaign.cleanup_status = TestingCampaign.CleanupStatus.PENDING
                    campaign.save(update_fields=["cleanup_status", "updated_at"])

            record_campaign_event(
                campaign=campaign,
                event_type="budget_reserved",
                reason=(
                    f"Reserved attempt #{attempt_number}"
                    + (f" (infra retry #{infra_retry_number})" if is_infra_retry else "")
                    + f" for {item.test_id}."
                ),
                metadata={
                    "attempt_uid": str(attempt.attempt_uid),
                    "item_id": item.pk,
                    "attempts_reserved": campaign.attempts_reserved,
                    "max_total_attempts": campaign.max_total_attempts,
                },
            )
            return BudgetReservation(attempt=attempt, fault_lease=fault_lease)

    def handle_deadline_if_expired(self, campaign: TestingCampaign) -> bool:
        now = timezone.now()
        if campaign.deadline_at and now >= campaign.deadline_at and not campaign.is_terminal:
            has_uncleaned = campaign.fault_leases.filter(
                status__in=[ActiveFaultLease.Status.ACTIVE, ActiveFaultLease.Status.CLEANUP_REQUESTED]
            ).exists()
            target_status = TestingCampaign.Status.CLEANING_UP if has_uncleaned else TestingCampaign.Status.TIMED_OUT
            transition_campaign(
                campaign.pk,
                target_status,
                reason="Campaign maximum wall-clock duration elapsed.",
                extra_updates={"final_outcome": TestingCampaign.Status.TIMED_OUT},
            )
            return True
        return False

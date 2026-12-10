"""Campaign orchestrator, runner lease coordination, reconciliation, and cleanup verification."""

import hashlib
import logging
import uuid
from datetime import timedelta
from typing import Any, Dict, List, Optional

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.intelligence.contracts import DecisionAction, SafetyStatus
from apps.intelligence.controller import DeterministicExecutionController
from apps.intelligence.redaction import redact_sensitive
from apps.projects.models import (
    ApprovedRegressionTest,
    RegressionExecution,
    TestCaseResult,
    TestRun,
)

from .budget import BudgetExhaustedError, ExecutionBudgetManager
from .lifecycle import (
    TERMINAL_STATUSES,
    InvalidStateTransition,
    record_campaign_event,
    transition_campaign,
)
from .models import (
    ActiveFaultLease,
    CampaignRunner,
    CampaignTestItem,
    ExecutionAttempt,
    TestingCampaign,
)
from .reporting import generate_campaign_report
from .safety import CampaignSafetyEngine, SafetyCheckResult
from .strategies import get_strategy

logger = logging.getLogger("apps.campaigns")

RUNNER_HEARTBEAT_TIMEOUT_SECONDS = 90


class CoordinatorError(Exception):
    def __init__(self, code: str, detail: str, status_code: int = 400):
        self.code = code
        self.detail = detail
        self.status_code = status_code
        super().__init__(detail)


class CampaignOrchestrator:
    """Coordinates campaign validation, dispatch, leases, Phase 7 policy evaluation, and cleanup."""

    def __init__(
        self,
        safety_engine: Optional[CampaignSafetyEngine] = None,
        budget_manager: Optional[ExecutionBudgetManager] = None,
        controller: Optional[DeterministicExecutionController] = None,
    ):
        self.safety_engine = safety_engine or CampaignSafetyEngine()
        self.budget_manager = budget_manager or ExecutionBudgetManager()
        self.controller = controller or DeterministicExecutionController()

    def register_or_heartbeat_runner(
        self,
        project,
        user,
        runner_uid: str,
        name: str = "",
        environment: str = "development",
        capabilities: Optional[Dict[str, Any]] = None,
    ) -> CampaignRunner:
        runner, _ = CampaignRunner.objects.update_or_create(
            project=project,
            runner_uid=runner_uid,
            defaults={
                "owner": user,
                "name": name or runner_uid,
                "environment": environment,
                "capabilities": capabilities or {},
                "status": CampaignRunner.Status.ONLINE,
            },
        )
        return runner

    def reclaim_expired_leases(self, project=None, campaign: Optional[TestingCampaign] = None) -> Dict[str, int]:
        """Reconcile stale runners, expired execution leases, and uncleaned faults after crashes/restarts."""
        now = timezone.now()
        stale_cutoff = now - timedelta(seconds=RUNNER_HEARTBEAT_TIMEOUT_SECONDS)

        runner_qs = CampaignRunner.objects.filter(status=CampaignRunner.Status.ONLINE, last_heartbeat_at__lt=stale_cutoff)
        if project is not None:
            runner_qs = runner_qs.filter(project=project)
        stale_runners = runner_qs.update(status=CampaignRunner.Status.STALE)

        attempt_qs = ExecutionAttempt.objects.filter(
            status__in=[
                ExecutionAttempt.Status.LEASED,
                ExecutionAttempt.Status.ACKNOWLEDGED,
                ExecutionAttempt.Status.RUNNING,
            ],
            lease_expires_at__lte=now,
        ).select_related("campaign", "item")
        if project is not None:
            attempt_qs = attempt_qs.filter(project=project)
        if campaign is not None:
            attempt_qs = attempt_qs.filter(campaign=campaign)

        expired_attempts = 0
        flagged_faults = 0
        for attempt in attempt_qs:
            with transaction.atomic():
                locked_attempt = ExecutionAttempt.objects.select_for_update().get(pk=attempt.pk)
                if locked_attempt.status not in (
                    ExecutionAttempt.Status.LEASED,
                    ExecutionAttempt.Status.ACKNOWLEDGED,
                    ExecutionAttempt.Status.RUNNING,
                ):
                    continue
                locked_attempt.status = ExecutionAttempt.Status.LEASE_EXPIRED
                locked_attempt.completed_at = now
                locked_attempt.runner_error = "Execution lease expired before runner submitted results."
                locked_attempt.save(update_fields=["status", "completed_at", "runner_error"])
                expired_attempts += 1

                # Reconcile any active fault tied to this expired attempt; never blindly retry fault!
                active_faults = locked_attempt.fault_leases.filter(
                    status=ActiveFaultLease.Status.ACTIVE
                )
                for fl in active_faults:
                    fl.status = (
                        ActiveFaultLease.Status.EXPIRED
                        if fl.expires_at <= now
                        else ActiveFaultLease.Status.CLEANUP_REQUESTED
                    )
                    fl.save(update_fields=["status"])
                    flagged_faults += 1

                locked_campaign = TestingCampaign.objects.select_for_update().get(pk=locked_attempt.campaign_id)
                locked_item = CampaignTestItem.objects.select_for_update().get(pk=locked_attempt.item_id)
                if locked_item.status == CampaignTestItem.ItemStatus.RUNNING:
                    locked_item.status = CampaignTestItem.ItemStatus.PENDING
                    locked_item.save(update_fields=["status"])
                if active_faults.exists():
                    locked_campaign.cleanup_status = TestingCampaign.CleanupStatus.INCOMPLETE
                    locked_campaign.save(update_fields=["cleanup_status", "updated_at"])

                record_campaign_event(
                    campaign=locked_campaign,
                    event_type="lease_expired",
                    reason=f"Execution lease expired for {locked_attempt.test_id} attempt #{locked_attempt.attempt_number}.",
                    metadata={"attempt_uid": str(locked_attempt.attempt_uid)},
                )

        # Also expire overdue ActiveFaultLeases whose deadline has passed
        overdue_faults = ActiveFaultLease.objects.filter(
            status=ActiveFaultLease.Status.ACTIVE,
            expires_at__lte=now,
        )
        if project is not None:
            overdue_faults = overdue_faults.filter(project=project)
        if campaign is not None:
            overdue_faults = overdue_faults.filter(campaign=campaign)
        for fl in overdue_faults:
            fl.status = ActiveFaultLease.Status.EXPIRED
            fl.save(update_fields=["status"])
            flagged_faults += 1
            TestingCampaign.objects.filter(
                pk=fl.campaign_id,
                cleanup_status=TestingCampaign.CleanupStatus.NOT_NEEDED,
            ).update(cleanup_status=TestingCampaign.CleanupStatus.INCOMPLETE)

        return {
            "stale_runners": stale_runners,
            "expired_attempts": expired_attempts,
            "flagged_faults": flagged_faults,
        }

    def validate_campaign(self, campaign: TestingCampaign, check_quotas: bool = True) -> Dict[str, Any]:
        items = list(campaign.items.select_related("approval__draft").order_by("order_index", "id"))
        errors: List[str] = []
        if not items:
            errors.append("Campaign must include at least one approved regression test.")

        for item in items:
            approval = item.approval
            computed = hashlib.sha256((approval.source or "").encode()).hexdigest()
            if not approval.source or approval.digest != computed:
                errors.append(f"Approved test '{item.test_id}' failed integrity verification.")
            if item.pinned_revision != approval.revision or item.pinned_digest != approval.digest:
                errors.append(f"Pinned revision/digest mismatch for '{item.test_id}'.")

        safety: SafetyCheckResult = self.safety_engine.validate_campaign_safety(campaign, check_quotas=check_quotas)
        if not safety.allowed:
            errors.extend(safety.violations)

        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "safety": {"allowed": safety.allowed, "reason": safety.reason, "violations": safety.violations},
        }

    def start_campaign(self, campaign: TestingCampaign, actor=None) -> TestingCampaign:
        if campaign.status not in (TestingCampaign.Status.DRAFT, TestingCampaign.Status.QUEUED):
            raise InvalidStateTransition(campaign.status, TestingCampaign.Status.RUNNING)

        validation = self.validate_campaign(campaign, check_quotas=True)
        if not validation["valid"]:
            record_campaign_event(
                campaign=campaign,
                event_type="safety_event",
                reason=validation["errors"][0],
                actor=actor,
                metadata={"errors": validation["errors"]},
            )
            raise CoordinatorError("campaign_validation_failed", validation["errors"][0], status_code=400)

        items = list(campaign.items.select_related("approval").order_by("order_index", "id"))
        now = timezone.now()
        snapshot = {
            "pinned_at": now.isoformat(),
            "environment": campaign.environment,
            "commit_sha": campaign.commit_sha,
            "strategy": campaign.strategy,
            "execution_mode": campaign.execution_mode,
            "max_total_attempts": campaign.max_total_attempts,
            "max_attempts_per_test": campaign.max_attempts_per_test,
            "max_concurrency": campaign.max_concurrency,
            "max_duration_seconds": campaign.max_duration_seconds,
            "execution_timeout_seconds": campaign.execution_timeout_seconds,
            "stop_on_failure": campaign.stop_on_failure,
            "approved_fault_config": campaign.approved_fault_config,
            "safety_policy": campaign.safety_policy,
            "items": [
                {
                    "id": item.pk,
                    "approval_id": item.approval_id,
                    "test_id": item.test_id,
                    "revision": item.pinned_revision,
                    "digest": item.pinned_digest,
                    "max_attempts": min(item.max_attempts, campaign.max_attempts_per_test),
                }
                for item in items
            ],
        }
        return transition_campaign(
            campaign.pk,
            TestingCampaign.Status.RUNNING,
            reason="Campaign configuration validated, revisions pinned, and execution started.",
            actor=actor,
            extra_updates={
                "pinned_snapshot": snapshot,
                "deadline_at": now + timedelta(seconds=campaign.max_duration_seconds),
            },
        )

    def pause_campaign(self, campaign: TestingCampaign, actor=None, reason: str = "") -> TestingCampaign:
        if campaign.status not in (TestingCampaign.Status.RUNNING, TestingCampaign.Status.QUEUED):
            raise InvalidStateTransition(campaign.status, TestingCampaign.Status.PAUSED)

        active_attempts = campaign.attempts.filter(
            status__in=[ExecutionAttempt.Status.LEASED, ExecutionAttempt.Status.ACKNOWLEDGED, ExecutionAttempt.Status.RUNNING]
        ).exists()
        active_faults = campaign.fault_leases.filter(status=ActiveFaultLease.Status.ACTIVE)
        if active_faults.exists():
            active_faults.update(status=ActiveFaultLease.Status.CLEANUP_REQUESTED)
            record_campaign_event(
                campaign=campaign,
                event_type="cleanup_event",
                reason="Requested fault cleanup before pausing campaign.",
                actor=actor,
            )

        target = (
            TestingCampaign.Status.PAUSING
            if (active_attempts or active_faults.exists())
            else TestingCampaign.Status.PAUSED
        )
        return transition_campaign(
            campaign.pk,
            target,
            reason=reason or "Campaign pause requested by authorized user.",
            actor=actor,
        )

    def resume_campaign(self, campaign: TestingCampaign, actor=None) -> TestingCampaign:
        if campaign.status != TestingCampaign.Status.PAUSED:
            raise InvalidStateTransition(campaign.status, TestingCampaign.Status.RUNNING)

        if campaign.cleanup_status == TestingCampaign.CleanupStatus.INTERVENTION_REQUIRED:
            raise CoordinatorError(
                "cleanup_intervention_required",
                "Cannot resume campaign while fault cleanup requires manual intervention.",
                status_code=409,
            )

        if campaign.deadline_at and timezone.now() >= campaign.deadline_at:
            transition_campaign(
                campaign.pk,
                TestingCampaign.Status.TIMED_OUT,
                reason="Campaign wall-clock deadline expired while paused.",
                actor=actor,
            )
            generate_campaign_report(TestingCampaign.objects.get(pk=campaign.pk))
            raise CoordinatorError("campaign_timed_out", "Campaign deadline elapsed while paused.", status_code=409)

        validation = self.validate_campaign(campaign, check_quotas=False)
        if not validation["valid"]:
            raise CoordinatorError("campaign_revalidation_failed", validation["errors"][0], status_code=400)

        return transition_campaign(
            campaign.pk,
            TestingCampaign.Status.RUNNING,
            reason="Campaign environment, budget, revisions, and safety revalidated; resumed.",
            actor=actor,
        )

    def cancel_campaign(self, campaign: TestingCampaign, actor=None, reason: str = "") -> TestingCampaign:
        if campaign.is_terminal:
            return campaign

        active_faults = campaign.fault_leases.filter(
            status__in=[ActiveFaultLease.Status.ACTIVE, ActiveFaultLease.Status.EXPIRED]
        )
        has_faults = active_faults.exists()
        if has_faults:
            active_faults.update(status=ActiveFaultLease.Status.CLEANUP_REQUESTED)
            record_campaign_event(
                campaign=campaign,
                event_type="cleanup_event",
                reason="Requested fault cleanup during campaign cancellation.",
                actor=actor,
            )

        active_attempts = campaign.attempts.filter(
            status__in=[ExecutionAttempt.Status.LEASED, ExecutionAttempt.Status.ACKNOWLEDGED, ExecutionAttempt.Status.RUNNING]
        ).exists()

        if has_faults or active_attempts:
            return transition_campaign(
                campaign.pk,
                TestingCampaign.Status.CANCELLING,
                reason=reason or "Cancellation requested; signalling runners and waiting for cleanup verification.",
                actor=actor,
                extra_updates={"final_outcome": TestingCampaign.Status.CANCELLED},
            )

        updated = transition_campaign(
            campaign.pk,
            TestingCampaign.Status.CANCELLED,
            reason=reason or "Campaign cancelled cleanly before further dispatch.",
            actor=actor,
            extra_updates={"final_outcome": TestingCampaign.Status.CANCELLED},
        )
        generate_campaign_report(updated)
        return updated

    def emergency_stop_campaign(self, campaign: TestingCampaign, actor=None, reason: str = "") -> TestingCampaign:
        if campaign.is_terminal:
            return campaign

        stop_reason = reason or "Emergency stop triggered."
        active_faults = campaign.fault_leases.filter(
            status__in=[ActiveFaultLease.Status.ACTIVE, ActiveFaultLease.Status.CLEANUP_REQUESTED, ActiveFaultLease.Status.EXPIRED]
        )
        has_faults = active_faults.exists()
        if has_faults:
            active_faults.update(status=ActiveFaultLease.Status.CLEANUP_REQUESTED)

        if has_faults:
            return transition_campaign(
                campaign.pk,
                TestingCampaign.Status.CLEANING_UP,
                reason=stop_reason,
                actor=actor,
                event_type="emergency_stop",
                extra_updates={
                    "emergency_stopped": True,
                    "final_outcome": TestingCampaign.Status.SAFETY_ABORTED,
                },
            )

        updated = transition_campaign(
            campaign.pk,
            TestingCampaign.Status.SAFETY_ABORTED,
            reason=stop_reason,
            actor=actor,
            event_type="emergency_stop",
            extra_updates={
                "emergency_stopped": True,
                "final_outcome": TestingCampaign.Status.SAFETY_ABORTED,
            },
        )
        generate_campaign_report(updated)
        return updated

    def _finalize_if_cleanup_satisfied(self, campaign: TestingCampaign) -> TestingCampaign:
        campaign.refresh_from_db()
        if campaign.is_terminal:
            return campaign

        unresolved_faults = campaign.fault_leases.filter(
            status__in=[
                ActiveFaultLease.Status.ACTIVE,
                ActiveFaultLease.Status.CLEANUP_REQUESTED,
                ActiveFaultLease.Status.EXPIRED,
                ActiveFaultLease.Status.CLEANUP_FAILED,
                ActiveFaultLease.Status.INTERVENTION_REQUIRED,
            ]
        )
        if unresolved_faults.exists():
            if campaign.status not in (TestingCampaign.Status.CLEANING_UP, TestingCampaign.Status.CANCELLING):
                transition_campaign(
                    campaign.pk,
                    TestingCampaign.Status.CLEANING_UP,
                    reason="Waiting for fault cleanup verification before completing campaign.",
                )
            return TestingCampaign.objects.get(pk=campaign.pk)

        target_outcome = campaign.final_outcome or TestingCampaign.Status.COMPLETED
        if target_outcome not in TERMINAL_STATUSES:
            target_outcome = TestingCampaign.Status.COMPLETED

        if campaign.status != TestingCampaign.Status.CLEANING_UP and target_outcome not in (
            TestingCampaign.Status.CANCELLED,
            TestingCampaign.Status.SAFETY_ABORTED,
            TestingCampaign.Status.TIMED_OUT,
            TestingCampaign.Status.FAILED,
            TestingCampaign.Status.COMPLETED,
        ):
            target_outcome = TestingCampaign.Status.COMPLETED

        final_campaign = transition_campaign(
            campaign.pk,
            target_outcome,
            reason=campaign.stop_reason or f"Campaign finalized as {target_outcome}.",
            extra_updates={
                "cleanup_status": (
                    TestingCampaign.CleanupStatus.VERIFIED
                    if campaign.fault_leases.exists()
                    else TestingCampaign.CleanupStatus.NOT_NEEDED
                )
            },
        )
        generate_campaign_report(final_campaign)
        return final_campaign

    def dispatch_next_attempt(
        self,
        campaign: TestingCampaign,
        runner: Optional[CampaignRunner] = None,
        runner_identifier: str = "",
    ) -> Dict[str, Any]:
        self.reclaim_expired_leases(project=campaign.project, campaign=campaign)
        campaign.refresh_from_db()

        if self.budget_manager.handle_deadline_if_expired(campaign):
            campaign.refresh_from_db()
            if campaign.is_terminal:
                generate_campaign_report(campaign)

        pending_cleanups = list(
            campaign.fault_leases.filter(
                status__in=[ActiveFaultLease.Status.CLEANUP_REQUESTED, ActiveFaultLease.Status.EXPIRED]
            ).values("id", "fault_type", "target", "parameters", "status")
        )

        if campaign.status == TestingCampaign.Status.PAUSING:
            active_attempts = campaign.attempts.filter(
                status__in=[ExecutionAttempt.Status.LEASED, ExecutionAttempt.Status.ACKNOWLEDGED, ExecutionAttempt.Status.RUNNING]
            ).exists()
            if not active_attempts and not pending_cleanups:
                campaign = transition_campaign(
                    campaign.pk,
                    TestingCampaign.Status.PAUSED,
                    reason="All active executions reached safe stopping point; campaign paused.",
                )
            return {
                "action": "cleanup_required" if pending_cleanups else "paused",
                "campaign_status": campaign.status,
                "cleanup_leases": pending_cleanups,
            }

        if campaign.status in (TestingCampaign.Status.CANCELLING, TestingCampaign.Status.CLEANING_UP):
            if pending_cleanups:
                return {
                    "action": "cleanup_required",
                    "campaign_status": campaign.status,
                    "cleanup_leases": pending_cleanups,
                }
            active_attempts = campaign.attempts.filter(
                status__in=[ExecutionAttempt.Status.LEASED, ExecutionAttempt.Status.ACKNOWLEDGED, ExecutionAttempt.Status.RUNNING]
            ).exists()
            if not active_attempts:
                campaign = self._finalize_if_cleanup_satisfied(campaign)
                return {"action": "stop", "campaign_status": campaign.status, "reason": campaign.stop_reason}
            return {"action": "wait", "campaign_status": campaign.status, "reason": "Waiting for active attempts to acknowledge stop."}

        if campaign.status != TestingCampaign.Status.RUNNING:
            return {"action": "stop", "campaign_status": campaign.status, "reason": campaign.stop_reason}

        # Re-verify safety before every dispatch
        safety = self.safety_engine.validate_campaign_safety(campaign, check_quotas=False)
        if not safety.allowed:
            self.emergency_stop_campaign(campaign, reason=f"Safety policy violation: {safety.reason}")
            campaign.refresh_from_db()
            return {"action": "stop", "campaign_status": campaign.status, "reason": safety.reason}

        # Do not dispatch new tests if an incomplete/unverified fault cleanup blocks safety
        if campaign.fault_leases.filter(
            status__in=[
                ActiveFaultLease.Status.CLEANUP_REQUESTED,
                ActiveFaultLease.Status.EXPIRED,
                ActiveFaultLease.Status.CLEANUP_FAILED,
                ActiveFaultLease.Status.INTERVENTION_REQUIRED,
            ]
        ).exists():
            return {
                "action": "cleanup_required",
                "campaign_status": campaign.status,
                "cleanup_leases": pending_cleanups,
            }

        items = list(campaign.items.select_related("approval__draft").order_by("order_index", "id"))
        active_attempts = list(
            campaign.attempts.select_related("item").filter(
                status__in=[ExecutionAttempt.Status.LEASED, ExecutionAttempt.Status.ACKNOWLEDGED, ExecutionAttempt.Status.RUNNING]
            )
        )

        strategy = get_strategy(campaign.strategy)
        candidates = strategy.select_next_items(campaign, items, active_attempts) if hasattr(strategy, "select_next_items") else strategy.select_eligible_items(campaign, items, active_attempts)

        if not candidates or campaign.attempts_reserved >= campaign.max_total_attempts:
            if active_attempts:
                return {"action": "wait", "campaign_status": campaign.status, "reason": "Concurrency slots busy."}

            # No more eligible items or budget exhausted -> determine completion vs failure
            any_failed = any(item.status in (CampaignTestItem.ItemStatus.FAILED, CampaignTestItem.ItemStatus.ERROR) for item in items)
            missing_mandatory = any(item.mandatory and item.attempts_completed == 0 for item in items)
            outcome = (
                TestingCampaign.Status.FAILED
                if (any_failed or (campaign.full_suite_mandatory and missing_mandatory))
                else TestingCampaign.Status.COMPLETED
            )
            stop_reason = (
                "Campaign finished with test or infrastructure failures."
                if outcome == TestingCampaign.Status.FAILED
                else "All eligible fixed-budget campaign attempts completed."
            )
            campaign = transition_campaign(
                campaign.pk,
                TestingCampaign.Status.CLEANING_UP if pending_cleanups else outcome,
                reason=stop_reason,
                extra_updates={"final_outcome": outcome},
            )
            if not pending_cleanups:
                generate_campaign_report(campaign)
            return {"action": "stop", "campaign_status": campaign.status, "reason": stop_reason}

        chosen = candidates[0]
        fault_cfg = chosen.fault_config or campaign.approved_fault_config or {}
        if fault_cfg and fault_cfg.get("fault_type"):
            fault_check = self.safety_engine.authorize_fault_dispatch(
                campaign, str(fault_cfg.get("target") or ""), fault_cfg
            )
            if not fault_check.allowed:
                return {"action": "wait", "campaign_status": campaign.status, "reason": fault_check.reason}

        try:
            reservation = self.budget_manager.reserve_attempt(
                campaign_id=campaign.pk,
                item_id=chosen.pk,
                runner=runner,
                runner_identifier=runner_identifier,
            )
        except BudgetExhaustedError as exc:
            return {"action": "wait" if exc.code == "concurrency_limit_reached" else "stop", "campaign_status": campaign.status, "reason": str(exc)}

        attempt = reservation.attempt
        approval = chosen.approval
        draft = approval.draft
        record_campaign_event(
            campaign=campaign,
            event_type="attempt_dispatched",
            reason=f"Dispatched {attempt.test_id} attempt #{attempt.attempt_number}.",
            metadata={"attempt_uid": str(attempt.attempt_uid), "runner": attempt.runner_identifier},
        )
        return {
            "action": "execute",
            "campaign_status": campaign.status,
            "attempt_uid": str(attempt.attempt_uid),
            "lease_token": str(attempt.lease_token),
            "lease_expires_at": attempt.lease_expires_at.isoformat(),
            "test_id": attempt.test_id,
            "source_kind": "faults" if draft.fault_id else "requirements",
            "source_id": draft.fault_id or draft.requirement_id,
            "criterion_index": draft.criterion_index,
            "revision": approval.revision,
            "digest": approval.digest,
            "source": approval.source,
            "attempt_number": attempt.attempt_number,
            "execution_timeout_seconds": campaign.execution_timeout_seconds,
            "fault_config": attempt.fault_config,
            "fault_lease_id": reservation.fault_lease.pk if reservation.fault_lease else None,
            "remaining_budget": campaign.remaining_budget,
        }

    def acknowledge_attempt(
        self,
        campaign: TestingCampaign,
        attempt_uid: str,
        lease_token: str,
        runner_uid: str = "",
    ) -> ExecutionAttempt:
        with transaction.atomic():
            attempt = ExecutionAttempt.objects.select_for_update().get(campaign=campaign, attempt_uid=attempt_uid)
            if str(attempt.lease_token) != str(lease_token):
                raise CoordinatorError("invalid_lease_token", "Lease token mismatch; worker fenced.", status_code=409)
            if attempt.status in (ExecutionAttempt.Status.LEASE_EXPIRED, ExecutionAttempt.Status.CANCELLED):
                raise CoordinatorError("lease_no_longer_active", f"Attempt is '{attempt.status}'.", status_code=409)
            if attempt.status == ExecutionAttempt.Status.COMPLETED:
                return attempt
            now = timezone.now()
            if attempt.lease_expires_at <= now:
                attempt.status = ExecutionAttempt.Status.LEASE_EXPIRED
                attempt.save(update_fields=["status"])
                raise CoordinatorError("lease_expired", "Attempt lease expired before acknowledgement.", status_code=409)
            attempt.status = ExecutionAttempt.Status.RUNNING
            attempt.acknowledged_at = attempt.acknowledged_at or now
            attempt.started_at = attempt.started_at or now
            if runner_uid:
                attempt.runner_identifier = runner_uid
            attempt.save(update_fields=["status", "acknowledged_at", "started_at", "runner_identifier"])
            return attempt

    def submit_attempt_result(
        self,
        campaign: TestingCampaign,
        attempt_uid: str,
        lease_token: str,
        payload: Dict[str, Any],
        user,
    ) -> Dict[str, Any]:
        with transaction.atomic():
            locked_campaign = TestingCampaign.objects.select_for_update().get(pk=campaign.pk)
            attempt = ExecutionAttempt.objects.select_for_update().select_related(
                "item__approval__draft"
            ).get(campaign=locked_campaign, attempt_uid=attempt_uid)

            if str(attempt.lease_token) != str(lease_token):
                raise CoordinatorError("invalid_lease_token", "Lease token mismatch; stale worker fenced.", status_code=409)

            # Idempotent duplicate result submission
            if attempt.status == ExecutionAttempt.Status.COMPLETED and attempt.test_run_id is not None:
                return {
                    "idempotent": True,
                    "attempt_uid": str(attempt.attempt_uid),
                    "run_id": attempt.test_run_id,
                    "decision": attempt.decision,
                    "decision_reason": attempt.decision_reason,
                    "campaign_status": locked_campaign.status,
                }

            if attempt.status == ExecutionAttempt.Status.LEASE_EXPIRED:
                raise CoordinatorError("lease_expired", "Execution lease expired; result rejected.", status_code=409)

            submitted_digest = str(payload.get("digest") or "")
            if submitted_digest != attempt.item.pinned_digest:
                raise CoordinatorError("digest_mismatch", "Submitted test digest does not match pinned approved revision.", status_code=409)

            req_id = payload.get("request_id") or str(attempt.attempt_uid)
            status_val = str(payload.get("status") or "error")
            output_clean = redact_sensitive(payload.get("output") or "", 3000)
            duration_ms = int(payload.get("duration_ms") or 0)
            commit_sha = str(payload.get("commit") or locked_campaign.commit_sha or ("0" * 40))
            dirty = bool(payload.get("dirty", False))
            measurements = payload.get("available_measurements") or {}
            runner_error = redact_sensitive(payload.get("runner_error") or "", 1000)
            cleanup_info = payload.get("cleanup") or {}

            passed_flag = status_val == "passed"
            failed_flag = status_val == "failed"

            series_label = f"campaign-{locked_campaign.pk}-item-{attempt.item_id}"
            existing_exec = RegressionExecution.objects.filter(request_id=req_id).select_related("run").first()
            if existing_exec:
                run = existing_exec.run
                reg_exec = existing_exec
            else:
                run = TestRun.objects.create(
                    project=locked_campaign.project,
                    executor=user,
                    suite_name=attempt.test_id,
                    commit=commit_sha,
                    environment=locked_campaign.environment,
                    dirty=dirty,
                    series=series_label,
                    attempt=attempt.attempt_number,
                    command="pytest " + attempt.test_id,
                    total_tests=1,
                    passed_tests=int(passed_flag),
                    failed_tests=int(failed_flag),
                    duration_ms=duration_ms,
                    status=status_val if status_val in ("passed", "failed", "error") else "error",
                    logs=output_clean,
                )
                TestCaseResult.objects.create(
                    run=run,
                    test_id=attempt.test_id,
                    outcome=status_val,
                    message=output_clean,
                    duration_ms=duration_ms,
                )
                reg_exec = RegressionExecution.objects.create(
                    run=run,
                    approval=attempt.item.approval,
                    request_id=req_id,
                    commit=commit_sha,
                    dirty=dirty,
                )

            # Evaluate Phase 7 deterministic policies cleanly; cancellation/safety work even if controller fails
            cancellation_requested = locked_campaign.status in (
                TestingCampaign.Status.CANCELLING,
                TestingCampaign.Status.CANCELLED,
            ) or status_val == "cancelled"
            safety_status = SafetyStatus.VIOLATED if locked_campaign.emergency_stopped else SafetyStatus.SAFE
            decision_record = None
            decision_str = DecisionAction.STOP_CANCELLED if cancellation_requested else DecisionAction.CONTINUE
            decision_reason = "Campaign cancellation requested." if cancellation_requested else "Recorded."
            try:
                effective_budget = min(attempt.item.max_attempts, locked_campaign.max_attempts_per_test)
                decision_record = self.controller.evaluate_regression_execution(
                    project=locked_campaign.project,
                    regression_execution=reg_exec,
                    max_attempts=effective_budget,
                    safety_status=safety_status,
                    safety_reason=locked_campaign.stop_reason if locked_campaign.emergency_stopped else "",
                    cancellation_requested=cancellation_requested,
                )
                decision_str = decision_record.decision
                decision_reason = decision_record.decision_reason
            except Exception as exc:
                logger.warning("Controller fallback on campaign=%s attempt=%s: %s", locked_campaign.pk, attempt.pk, exc)
                if status_val == "failed":
                    decision_str = DecisionAction.STOP_FAILURE
                    decision_reason = "Assertion failure recorded (deterministic fallback)."
                elif status_val != "passed":
                    decision_str = DecisionAction.STOP_EXECUTION_ERROR
                    decision_reason = "Execution error recorded (deterministic fallback)."

            # Process any fault cleanup telemetry submitted with this attempt
            cleanup_result_status = attempt.cleanup_status
            if attempt.fault_leases.exists():
                if isinstance(cleanup_info, dict) and cleanup_info.get("verified") is True:
                    attempt.fault_leases.update(
                        status=ActiveFaultLease.Status.CLEANED,
                        cleaned_at=timezone.now(),
                        verified_by_runner=attempt.runner_identifier,
                        verification_details=cleanup_info,
                    )
                    cleanup_result_status = "verified"
                elif isinstance(cleanup_info, dict) and cleanup_info.get("verified") is False:
                    attempt.fault_leases.update(
                        status=ActiveFaultLease.Status.INTERVENTION_REQUIRED,
                        verification_details=cleanup_info,
                    )
                    cleanup_result_status = "intervention_required"
                    locked_campaign.cleanup_status = TestingCampaign.CleanupStatus.INTERVENTION_REQUIRED

            now = timezone.now()
            attempt.test_run = run
            attempt.decision_record = decision_record
            attempt.status = ExecutionAttempt.Status.COMPLETED
            attempt.assertion_outcome = status_val
            attempt.runner_error = runner_error
            attempt.available_measurements = measurements if isinstance(measurements, dict) else {}
            attempt.decision = decision_str
            attempt.decision_reason = decision_reason
            attempt.safety_status = safety_status
            attempt.cleanup_status = cleanup_result_status
            attempt.completed_at = now
            attempt.duration_ms = duration_ms
            attempt.save()

            item = attempt.item
            item.attempts_completed += 1
            item.last_decision = decision_str
            item.last_decision_reason = decision_reason
            if status_val == "failed":
                item.status = CampaignTestItem.ItemStatus.FAILED
            elif status_val in ("error", "skipped"):
                item.status = CampaignTestItem.ItemStatus.ERROR
            elif status_val == "cancelled":
                item.status = CampaignTestItem.ItemStatus.CANCELLED
            elif item.attempts_completed >= min(item.max_attempts, locked_campaign.max_attempts_per_test):
                item.status = CampaignTestItem.ItemStatus.PASSED
            else:
                item.status = CampaignTestItem.ItemStatus.PENDING
            item.save()

            locked_campaign.attempts_completed += 1
            if status_val == "passed":
                locked_campaign.passed_attempts += 1
            elif status_val == "failed":
                locked_campaign.failed_attempts += 1
            else:
                locked_campaign.error_attempts += 1
            locked_campaign.save(
                update_fields=[
                    "attempts_completed",
                    "passed_attempts",
                    "failed_attempts",
                    "error_attempts",
                    "cleanup_status",
                    "updated_at",
                ]
            )

            record_campaign_event(
                campaign=locked_campaign,
                event_type="attempt_completed",
                reason=f"{attempt.test_id} attempt #{attempt.attempt_number}: {status_val} -> {decision_str}",
                metadata={"attempt_uid": str(attempt.attempt_uid), "run_id": run.pk, "decision": decision_str},
            )
            try:
                from apps.telemetry.pipeline import TelemetryIngestionPipeline

                TelemetryIngestionPipeline().ingest_batch(
                    project=locked_campaign.project,
                    payload={
                        "observations": measurements.get("observations", []) if isinstance(measurements, dict) else [],
                        "logs": measurements.get("logs", []) if isinstance(measurements, dict) else [],
                        "windows": measurements.get("windows", []) if isinstance(measurements, dict) else [],
                        "runner_id": attempt.runner_identifier,
                        "runner_error": runner_error,
                    },
                    run=run,
                    campaign=locked_campaign,
                    attempt=attempt,
                )
            except Exception as exc:
                logger.warning("Non-fatal telemetry ingestion error for run=%s: %s", run.pk, exc)

            # Phases 11-14 non-fatal shadow ML prediction, anomaly detection, and gated adaptive evaluation
            try:
                from apps.telemetry.features import TemporalFeatureExtractor
                from apps.ml_models.adaptive_engine import AdaptiveDecisionArbiter
                from apps.ml_models.detect_pipeline import AnomalyDetector

                feats_bundle = TemporalFeatureExtractor().extract(
                    project=locked_campaign.project,
                    prediction_timestamp=timezone.now(),
                    test_id=attempt.test_id,
                    environment=locked_campaign.environment,
                    fault_config=attempt.fault_config,
                )
                feat_dict = dict(feats_bundle.get("features") or {})
                if isinstance(measurements, dict):
                    if measurements.get("mean_latency_ms") is not None:
                        feat_dict["current_mean_latency_ms"] = measurements.get("mean_latency_ms")
                    if measurements.get("error_rate_percent") is not None:
                        feat_dict["current_error_rate_percent"] = measurements.get("error_rate_percent")
                    if measurements.get("memory_mb") is not None:
                        feat_dict["target_memory_mb"] = measurements.get("memory_mb")

                fault_type_str = str((attempt.fault_config or {}).get("fault_type") or "none")
                anom = AnomalyDetector().assess(
                    project=locked_campaign.project,
                    test_id=attempt.test_id,
                    environment=locked_campaign.environment,
                    features=feat_dict,
                    fault_type=fault_type_str,
                    fault_expected=fault_type_str != "none",
                    test_run=run,
                    campaign=locked_campaign,
                    persist_event=True,
                )

                policy_obj = locked_campaign.adaptive_policy
                if policy_obj is not None or locked_campaign.pinned_model is not None:
                    completed_outcomes = list(
                        item.attempts.filter(status=ExecutionAttempt.Status.COMPLETED)
                        .order_by("-attempt_number")
                        .values_list("assertion_outcome", flat=True)
                    )
                    failures_observed = sum(1 for o in completed_outcomes if o != "passed")
                    consecutive_passes = 0
                    for o in completed_outcomes:
                        if o == "passed":
                            consecutive_passes += 1
                        else:
                            break
                    arb_res = AdaptiveDecisionArbiter().decide(
                        project=locked_campaign.project,
                        execution_outcome=status_val,
                        attempt_number=item.attempts_completed,
                        max_attempts=min(item.max_attempts, locked_campaign.max_attempts_per_test),
                        consecutive_passes=consecutive_passes,
                        failures_observed=failures_observed,
                        environment=locked_campaign.environment,
                        safety_status=safety_status,
                        cancellation_requested=cancellation_requested,
                        features=feat_dict,
                        policy=policy_obj,
                        anomaly_severity=anom.get("severity_score"),
                        campaign=locked_campaign,
                        attempt=attempt,
                        persist=True,
                    )
                    if (
                        arb_res["final_action"] == DecisionAction.STOP_SUFFICIENT_EVIDENCE
                        and status_val == "passed"
                        and item.status == CampaignTestItem.ItemStatus.PENDING
                    ):
                        item.status = CampaignTestItem.ItemStatus.PASSED
                        item.last_decision = DecisionAction.STOP_SUFFICIENT_EVIDENCE
                        item.last_decision_reason = str(arb_res["explanation"])
                        item.save(update_fields=["status", "last_decision", "last_decision_reason"])
            except Exception as exc:
                logger.warning("Non-fatal ML/anomaly evaluation error for run=%s: %s", run.pk, exc)

        # Evaluate campaign-level state progression outside inner savepoint
        campaign_after = TestingCampaign.objects.get(pk=campaign.pk)
        if not campaign_after.is_terminal:
            strategy = get_strategy(campaign_after.strategy)
            has_uncleaned = campaign_after.fault_leases.filter(
                status__in=[
                    ActiveFaultLease.Status.ACTIVE,
                    ActiveFaultLease.Status.CLEANUP_REQUESTED,
                    ActiveFaultLease.Status.EXPIRED,
                    ActiveFaultLease.Status.CLEANUP_FAILED,
                    ActiveFaultLease.Status.INTERVENTION_REQUIRED,
                ]
            ).exists()

            if campaign_after.status == TestingCampaign.Status.CANCELLING:
                if not campaign_after.attempts.filter(
                    status__in=[ExecutionAttempt.Status.LEASED, ExecutionAttempt.Status.ACKNOWLEDGED, ExecutionAttempt.Status.RUNNING]
                ).exists() and not has_uncleaned:
                    campaign_after = self._finalize_if_cleanup_satisfied(campaign_after)
            elif campaign_after.status == TestingCampaign.Status.PAUSING:
                if not campaign_after.attempts.filter(
                    status__in=[ExecutionAttempt.Status.LEASED, ExecutionAttempt.Status.ACKNOWLEDGED, ExecutionAttempt.Status.RUNNING]
                ).exists() and not has_uncleaned:
                    campaign_after = transition_campaign(
                        campaign_after.pk,
                        TestingCampaign.Status.PAUSED,
                        reason="Active attempt finished; campaign paused.",
                    )
            elif status_val == "failed" and strategy.should_stop_campaign_on_failure(campaign_after, attempt.item):
                next_state = TestingCampaign.Status.CLEANING_UP if has_uncleaned else TestingCampaign.Status.FAILED
                campaign_after = transition_campaign(
                    campaign_after.pk,
                    next_state,
                    reason=f"Stopped on assertion failure in '{attempt.test_id}'.",
                    extra_updates={"final_outcome": TestingCampaign.Status.FAILED},
                )
                if next_state == TestingCampaign.Status.FAILED:
                    generate_campaign_report(campaign_after)
            elif status_val == "error" and campaign_after.stop_on_failure:
                next_state = TestingCampaign.Status.CLEANING_UP if has_uncleaned else TestingCampaign.Status.FAILED
                campaign_after = transition_campaign(
                    campaign_after.pk,
                    next_state,
                    reason=f"Stopped on runner/fixture error in '{attempt.test_id}'.",
                    extra_updates={"final_outcome": TestingCampaign.Status.FAILED},
                )
                if next_state == TestingCampaign.Status.FAILED:
                    generate_campaign_report(campaign_after)
            elif campaign_after.status == TestingCampaign.Status.RUNNING:
                active_remaining = campaign_after.attempts.filter(
                    status__in=[
                        ExecutionAttempt.Status.LEASED,
                        ExecutionAttempt.Status.ACKNOWLEDGED,
                        ExecutionAttempt.Status.RUNNING,
                    ]
                ).exists()
                if not active_remaining:
                    items_all = list(campaign_after.items.all())
                    any_eligible = any(
                        it.status not in (
                            CampaignTestItem.ItemStatus.CANCELLED,
                            CampaignTestItem.ItemStatus.SKIPPED,
                            CampaignTestItem.ItemStatus.FAILED,
                            CampaignTestItem.ItemStatus.ERROR,
                        )
                        and it.attempts_reserved < min(it.max_attempts, campaign_after.max_attempts_per_test)
                        for it in items_all
                    )
                    if not any_eligible or campaign_after.attempts_reserved >= campaign_after.max_total_attempts:
                        any_failed = any(
                            it.status in (CampaignTestItem.ItemStatus.FAILED, CampaignTestItem.ItemStatus.ERROR)
                            for it in items_all
                        )
                        missing_mandatory = any(it.mandatory and it.attempts_completed == 0 for it in items_all)
                        outcome = (
                            TestingCampaign.Status.FAILED
                            if (any_failed or (campaign_after.full_suite_mandatory and missing_mandatory))
                            else TestingCampaign.Status.COMPLETED
                        )
                        stop_reason = (
                            "Campaign finished with test or infrastructure failures."
                            if outcome == TestingCampaign.Status.FAILED
                            else "All eligible fixed-budget campaign attempts completed."
                        )
                        next_state = TestingCampaign.Status.CLEANING_UP if has_uncleaned else outcome
                        preserved_cleanup = (
                            campaign_after.cleanup_status
                            if campaign_after.cleanup_status in (
                                TestingCampaign.CleanupStatus.INTERVENTION_REQUIRED,
                                TestingCampaign.CleanupStatus.FAILED,
                                TestingCampaign.CleanupStatus.INCOMPLETE,
                            )
                            else TestingCampaign.CleanupStatus.PENDING
                        )
                        campaign_after = transition_campaign(
                            campaign_after.pk,
                            next_state,
                            reason=stop_reason,
                            extra_updates={
                                "final_outcome": outcome,
                                "cleanup_status": (
                                    preserved_cleanup
                                    if has_uncleaned
                                    else (
                                        TestingCampaign.CleanupStatus.VERIFIED
                                        if campaign_after.fault_leases.exists()
                                        else TestingCampaign.CleanupStatus.NOT_NEEDED
                                    )
                                ),
                            },
                        )
                        if not has_uncleaned:
                            generate_campaign_report(campaign_after)

        return {
            "idempotent": False,
            "attempt_uid": str(attempt.attempt_uid),
            "run_id": run.pk,
            "decision": decision_str,
            "decision_reason": decision_reason,
            "campaign_status": campaign_after.status,
            "cleanup_status": campaign_after.cleanup_status,
        }

    def verify_fault_cleanup(
        self,
        campaign: TestingCampaign,
        fault_lease_id: int,
        verified: bool,
        runner_uid: str = "",
        details: Optional[Dict[str, Any]] = None,
    ) -> ActiveFaultLease:
        with transaction.atomic():
            lease = ActiveFaultLease.objects.select_for_update().get(pk=fault_lease_id, campaign=campaign)
            now = timezone.now()
            if lease.status == ActiveFaultLease.Status.CLEANED and verified:
                return lease

            if verified:
                lease.status = ActiveFaultLease.Status.CLEANED
                lease.cleaned_at = now
                lease.verified_by_runner = runner_uid
                lease.verification_details = details or {"verified": True}
                lease.save()
                record_campaign_event(
                    campaign=campaign,
                    event_type="cleanup_event",
                    reason=f"Verified cleanup for fault lease #{lease.pk} ({lease.fault_type} on {lease.target}).",
                    metadata={"fault_lease_id": lease.pk, "verified": True},
                )
            else:
                lease.status = ActiveFaultLease.Status.INTERVENTION_REQUIRED
                lease.verified_by_runner = runner_uid
                lease.verification_details = details or {"verified": False}
                lease.save()
                TestingCampaign.objects.filter(pk=campaign.pk).update(
                    cleanup_status=TestingCampaign.CleanupStatus.INTERVENTION_REQUIRED
                )
                record_campaign_event(
                    campaign=campaign,
                    event_type="cleanup_event",
                    reason=f"Cleanup verification FAILED for fault lease #{lease.pk}; manual intervention required.",
                    metadata={"fault_lease_id": lease.pk, "verified": False},
                )
                return lease

        # Check if all leases for this campaign are now clean
        campaign.refresh_from_db()
        if not campaign.fault_leases.filter(
            status__in=[
                ActiveFaultLease.Status.ACTIVE,
                ActiveFaultLease.Status.CLEANUP_REQUESTED,
                ActiveFaultLease.Status.EXPIRED,
                ActiveFaultLease.Status.CLEANUP_FAILED,
                ActiveFaultLease.Status.INTERVENTION_REQUIRED,
            ]
        ).exists():
            if campaign.status in (TestingCampaign.Status.CLEANING_UP, TestingCampaign.Status.CANCELLING):
                self._finalize_if_cleanup_satisfied(campaign)
            elif campaign.status == TestingCampaign.Status.PAUSING:
                if not campaign.attempts.filter(
                    status__in=[ExecutionAttempt.Status.LEASED, ExecutionAttempt.Status.ACKNOWLEDGED, ExecutionAttempt.Status.RUNNING]
                ).exists():
                    transition_campaign(
                        campaign.pk,
                        TestingCampaign.Status.PAUSED,
                        reason="Fault cleanup verified; campaign paused safely.",
                    )
            else:
                TestingCampaign.objects.filter(pk=campaign.pk).update(
                    cleanup_status=TestingCampaign.CleanupStatus.VERIFIED
                )
        return lease

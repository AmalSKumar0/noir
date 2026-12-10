"""Deterministic execution strategies accommodating future ML test prioritization."""

from abc import ABC, abstractmethod
from typing import List, Sequence

from .models import ActiveFaultLease, CampaignTestItem, ExecutionAttempt, TestingCampaign


class ExecutionStrategy(ABC):
    """Strategy interface selecting eligible tests without coupling to runner mechanics."""

    name: str

    @abstractmethod
    def select_eligible_items(
        self,
        campaign: TestingCampaign,
        items: Sequence[CampaignTestItem],
        active_attempts: Sequence[ExecutionAttempt],
    ) -> List[CampaignTestItem]:
        """Return ordered eligible items ready for budget reservation & dispatch."""

    @abstractmethod
    def should_stop_campaign_on_failure(self, campaign: TestingCampaign, failed_item: CampaignTestItem) -> bool:
        """Whether an assertion failure on failed_item stops the whole campaign."""


def _item_has_remaining_budget(campaign: TestingCampaign, item: CampaignTestItem) -> bool:
    cap = min(item.max_attempts, campaign.max_attempts_per_test)
    return item.attempts_reserved < cap


def _item_target(campaign: TestingCampaign, item: CampaignTestItem) -> str:
    cfg = item.fault_config or campaign.approved_fault_config or {}
    return str(item.target_component or cfg.get("target") or "").strip().lower()


def _base_eligible(campaign: TestingCampaign, items: Sequence[CampaignTestItem]) -> List[CampaignTestItem]:
    eligible: List[CampaignTestItem] = []
    for item in items:
        if item.status in (
            CampaignTestItem.ItemStatus.CANCELLED,
            CampaignTestItem.ItemStatus.SKIPPED,
            CampaignTestItem.ItemStatus.FAILED,
            CampaignTestItem.ItemStatus.ERROR,
        ):
            continue
        if not _item_has_remaining_budget(campaign, item):
            continue
        eligible.append(item)
    return eligible


class SequentialStrategy(ExecutionStrategy):
    name = TestingCampaign.Strategy.SEQUENTIAL

    def select_eligible_items(self, campaign, items, active_attempts):
        if active_attempts:
            return []
        eligible = _base_eligible(campaign, items)
        return eligible[:1]

    def should_stop_campaign_on_failure(self, campaign, failed_item):
        return bool(campaign.stop_on_failure)


class ControlledParallelStrategy(ExecutionStrategy):
    name = TestingCampaign.Strategy.CONTROLLED_PARALLEL

    def select_eligible_items(self, campaign, items, active_attempts):
        slots = max(0, campaign.max_concurrency - len(active_attempts))
        if slots == 0:
            return []

        active_item_ids = {a.item_id for a in active_attempts}
        busy_targets = {
            t
            for t in (
                _item_target(campaign, a.item)
                for a in active_attempts
            )
            if t
        }
        busy_targets.update(
            t.lower()
            for t in ActiveFaultLease.objects.filter(
                project=campaign.project,
                status__in=[ActiveFaultLease.Status.ACTIVE, ActiveFaultLease.Status.CLEANUP_REQUESTED],
            ).values_list("target", flat=True)
        )

        chosen: List[CampaignTestItem] = []
        for item in _base_eligible(campaign, items):
            if item.pk in active_item_ids:
                continue
            target = _item_target(campaign, item)
            # Prevent conflicting fault experiments simultaneously against shared targets
            if target and (item.fault_config or campaign.approved_fault_config) and target in busy_targets:
                continue
            chosen.append(item)
            if target and (item.fault_config or campaign.approved_fault_config):
                busy_targets.add(target)
            if len(chosen) >= slots:
                break
        return chosen

    def should_stop_campaign_on_failure(self, campaign, failed_item):
        return bool(campaign.stop_on_failure)


class FixedBudgetStrategy(ExecutionStrategy):
    name = TestingCampaign.Strategy.FIXED_BUDGET

    def select_eligible_items(self, campaign, items, active_attempts):
        if active_attempts and campaign.max_concurrency <= 1:
            return []
        active_ids = {a.item_id for a in active_attempts}
        return [item for item in _base_eligible(campaign, items) if item.pk not in active_ids][:1]

    def should_stop_campaign_on_failure(self, campaign, failed_item):
        return bool(campaign.stop_on_failure)


class StopOnFailureStrategy(ExecutionStrategy):
    name = TestingCampaign.Strategy.STOP_ON_FAILURE

    def select_eligible_items(self, campaign, items, active_attempts):
        if active_attempts and campaign.max_concurrency <= 1:
            return []
        active_ids = {a.item_id for a in active_attempts}
        return [item for item in _base_eligible(campaign, items) if item.pk not in active_ids][:1]

    def should_stop_campaign_on_failure(self, campaign, failed_item):
        return bool(campaign.stop_on_failure)


class FullSuiteStrategy(ExecutionStrategy):
    name = TestingCampaign.Strategy.FULL_SUITE

    def select_eligible_items(self, campaign, items, active_attempts):
        if active_attempts and campaign.max_concurrency <= 1:
            return []
        active_ids = {a.item_id for a in active_attempts}
        eligible = [item for item in _base_eligible(campaign, items) if item.pk not in active_ids]
        # Mandatory items prioritized deterministically first, then remaining items
        eligible.sort(key=lambda item: (0 if item.mandatory else 1, item.attempts_completed, item.order_index))
        return eligible[: max(1, campaign.max_concurrency - len(active_attempts))]

    def should_stop_campaign_on_failure(self, campaign, failed_item):
        # Full-suite continues unrelated tests unless stop_on_failure is explicitly forced
        return bool(campaign.stop_on_failure)


STRATEGIES = {
    TestingCampaign.Strategy.SEQUENTIAL: SequentialStrategy(),
    TestingCampaign.Strategy.CONTROLLED_PARALLEL: ControlledParallelStrategy(),
    TestingCampaign.Strategy.FIXED_BUDGET: FixedBudgetStrategy(),
    TestingCampaign.Strategy.STOP_ON_FAILURE: StopOnFailureStrategy(),
    TestingCampaign.Strategy.FULL_SUITE: FullSuiteStrategy(),
}


def get_strategy(name: str) -> ExecutionStrategy:
    return STRATEGIES.get(name, STRATEGIES[TestingCampaign.Strategy.SEQUENTIAL])

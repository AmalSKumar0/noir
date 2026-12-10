"""Phase 13 Offline Policy Simulator: replay historical fixed-budget Noir Lab sequences."""

from collections import defaultdict
from typing import Any, Dict, List, Optional

from apps.intelligence.contracts import DecisionAction
from apps.lab.models import LabDatasetVersion

from .adaptive_engine import AdaptiveDecisionArbiter
from .models import AdaptivePolicy, AdaptiveSimulationResult, RegisteredModel


class AdaptivePolicySimulator:
    """Replays real historical sequences without future data leakage to measure attempts saved vs missed failures."""

    def simulate_dataset(
        self,
        project,
        dataset: LabDatasetVersion,
        policy: Optional[AdaptivePolicy] = None,
        model: Optional[RegisteredModel] = None,
        mode: str = AdaptivePolicy.Mode.STATISTICAL_ADAPTIVE,
        confidence_level: float = 0.95,
        max_acceptable_failure_risk: float = 0.08,
        remaining_budget_risk_threshold: float = 0.20,
        min_attempts_before_early_stop: int = 3,
    ) -> AdaptiveSimulationResult:
        if dataset.project_id != project.pk:
            raise ValueError("Dataset belongs to a different project.")

        effective_policy = policy
        if effective_policy is None:
            effective_policy = AdaptivePolicy(
                project=project,
                name="ephemeral-simulation",
                mode=mode,
                rollout_stage=AdaptivePolicy.RolloutStage.APPROVED_OPERATIONAL,
                confidence_level=confidence_level,
                max_acceptable_failure_risk=max_acceptable_failure_risk,
                remaining_budget_risk_threshold=remaining_budget_risk_threshold,
                min_attempts_before_early_stop=min_attempts_before_early_stop,
                require_state_reset_for_early_stop=False,
                active_model=model,
            )

        grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for rec in dataset.records or []:
            grouped[str(rec.get("sequence_group_id"))].append(rec)

        arbiter = AdaptiveDecisionArbiter()
        baseline_attempts = 0
        adaptive_attempts = 0
        failures_missed = 0
        total_sequences_with_later_failures = 0

        for _, seq in grouped.items():
            seq.sort(key=lambda r: int(r.get("attempt_number") or 0))
            max_attempts = len(seq)
            baseline_attempts += max_attempts
            consecutive_passes = 0
            failures_observed = 0
            stopped_at = max_attempts
            early_stopped_by_evidence = False

            for idx, rec in enumerate(seq):
                lbl = rec.get("labels") or {}
                outcome = str(lbl.get("execution_outcome") or "error")
                if outcome == "passed":
                    consecutive_passes += 1
                elif outcome == "failed":
                    consecutive_passes = 0
                    failures_observed += 1
                decision = arbiter.decide(
                    project=project,
                    execution_outcome=outcome,
                    attempt_number=idx + 1,
                    max_attempts=max_attempts,
                    consecutive_passes=consecutive_passes,
                    failures_observed=failures_observed,
                    environment=str(rec.get("environment") or "lab-local"),
                    features=rec.get("features") or {},
                    policy=effective_policy,
                    attempts_independent=True,
                    persist=False,
                )
                if decision["final_action"] in (
                    DecisionAction.STOP_FAILURE,
                    DecisionAction.STOP_EXECUTION_ERROR,
                    DecisionAction.STOP_SUFFICIENT_EVIDENCE,
                    DecisionAction.STOP_BUDGET_EXHAUSTED,
                ):
                    stopped_at = idx + 1
                    early_stopped_by_evidence = decision["final_action"] == DecisionAction.STOP_SUFFICIENT_EVIDENCE
                    break

            adaptive_attempts += stopped_at
            unobserved_tail = seq[stopped_at:]
            had_tail_failure = any((r.get("labels") or {}).get("execution_outcome") == "failed" for r in unobserved_tail)
            if any((r.get("labels") or {}).get("execution_outcome") == "failed" for r in seq):
                total_sequences_with_later_failures += 1
            if early_stopped_by_evidence and had_tail_failure:
                failures_missed += 1

        saved = baseline_attempts - adaptive_attempts
        savings_pct = round((saved / baseline_attempts) * 100.0, 2) if baseline_attempts else 0.0
        missed_rate = round(failures_missed / max(1, len(grouped)), 4)
        passed_acceptance = missed_rate <= 0.10

        return AdaptiveSimulationResult.objects.create(
            project=project,
            dataset_version=dataset,
            policy=policy,
            registered_model=model or (policy.active_model if policy else None),
            sequences_evaluated=len(grouped),
            baseline_total_attempts=baseline_attempts,
            adaptive_total_attempts=adaptive_attempts,
            attempts_saved=saved,
            savings_percent=savings_pct,
            failures_missed=failures_missed,
            missed_failure_rate=missed_rate,
            passed_acceptance=passed_acceptance,
            summary={
                "mode": effective_policy.mode,
                "sequences_with_failures": total_sequences_with_later_failures,
                "savings_percent": savings_pct,
                "missed_failure_rate": missed_rate,
            },
        )

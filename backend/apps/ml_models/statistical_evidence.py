"""Phase 13 Sequential Statistical Evidence Engine with time-uniform alpha spending."""

import math
from dataclasses import dataclass
from typing import Any, Dict


@dataclass(frozen=True)
class StatisticalEvidenceAssessment:
    eligible_for_early_stop: bool
    consecutive_passes: int
    failures_observed: int
    attempts_independent: bool
    confidence_level: float
    alpha_spent_per_look: float
    upper_failure_rate_bound: float
    remaining_budget_risk_bound: float
    reason: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "eligible_for_early_stop": self.eligible_for_early_stop,
            "consecutive_passes": self.consecutive_passes,
            "failures_observed": self.failures_observed,
            "attempts_independent": self.attempts_independent,
            "confidence_level": self.confidence_level,
            "alpha_spent_per_look": self.alpha_spent_per_look,
            "upper_failure_rate_bound": self.upper_failure_rate_bound,
            "remaining_budget_risk_bound": self.remaining_budget_risk_bound,
            "reason": self.reason,
        }


def evaluate_statistical_evidence(
    consecutive_passes: int,
    failures_observed: int,
    remaining_budget: int,
    max_attempts: int = 10,
    min_attempts: int = 3,
    confidence_level: float = 0.95,
    max_acceptable_failure_risk: float = 0.08,
    remaining_budget_risk_threshold: float = 0.25,
    attempts_independent: bool = True,
) -> StatisticalEvidenceAssessment:
    """Sequential hypothesis bound preventing early-stopping overconfidence or dependent-state assumptions."""
    total_looks = max(1, int(max_attempts))
    alpha = max(1e-4, min(0.5, 1.0 - float(confidence_level)))
    # Uniform alpha-spending across sequential stopping checkpoints guarantees total Type-I error <= alpha
    alpha_k = alpha / total_looks

    if failures_observed > 0 or consecutive_passes <= 0:
        return StatisticalEvidenceAssessment(
            eligible_for_early_stop=False,
            consecutive_passes=consecutive_passes,
            failures_observed=failures_observed,
            attempts_independent=attempts_independent,
            confidence_level=confidence_level,
            alpha_spent_per_look=round(alpha_k, 6),
            upper_failure_rate_bound=1.0,
            remaining_budget_risk_bound=1.0,
            reason="Zero-failure statistical stopping is invalid after an observed failure or zero passes.",
        )

    if not attempts_independent:
        return StatisticalEvidenceAssessment(
            eligible_for_early_stop=False,
            consecutive_passes=consecutive_passes,
            failures_observed=failures_observed,
            attempts_independent=False,
            confidence_level=confidence_level,
            alpha_spent_per_look=round(alpha_k, 6),
            upper_failure_rate_bound=1.0,
            remaining_budget_risk_bound=1.0,
            reason="Attempts are marked stateful/dependent; independence assumption required for statistical stopping fails.",
        )

    k = int(consecutive_passes)
    p_upper = 1.0 - math.pow(alpha_k, 1.0 / max(1, k))
    rem_risk = 1.0 - math.pow(max(0.0, 1.0 - p_upper), max(0, int(remaining_budget)))

    if k < min_attempts:
        return StatisticalEvidenceAssessment(
            eligible_for_early_stop=False,
            consecutive_passes=k,
            failures_observed=0,
            attempts_independent=True,
            confidence_level=confidence_level,
            alpha_spent_per_look=round(alpha_k, 6),
            upper_failure_rate_bound=round(p_upper, 6),
            remaining_budget_risk_bound=round(rem_risk, 6),
            reason=f"Only {k}/{min_attempts} minimum consecutive passing attempts observed.",
        )

    eligible = (p_upper <= max_acceptable_failure_risk) and (rem_risk <= remaining_budget_risk_threshold)
    reason = (
        f"Sequential confidence bound p_upper={p_upper:.4f} <= {max_acceptable_failure_risk:.4f} and "
        f"remaining_risk={rem_risk:.4f} <= {remaining_budget_risk_threshold:.4f}."
        if eligible
        else (
            f"Statistical risk bounds remain above thresholds (p_upper={p_upper:.4f}, "
            f"remaining_risk={rem_risk:.4f}); continue fixed-budget checks."
        )
    )
    return StatisticalEvidenceAssessment(
        eligible_for_early_stop=eligible,
        consecutive_passes=k,
        failures_observed=0,
        attempts_independent=True,
        confidence_level=confidence_level,
        alpha_spent_per_look=round(alpha_k, 6),
        upper_failure_rate_bound=round(p_upper, 6),
        remaining_budget_risk_bound=round(rem_risk, 6),
        reason=reason,
    )

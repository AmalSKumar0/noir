"""Phase 13 Adaptive Decision Engine: deterministic safety/policy arbitration over ML and statistical signals."""

from datetime import timedelta
from typing import Any, Dict, Optional

from django.utils import timezone

from apps.intelligence.contracts import DecisionAction, SafetyStatus

from .models import AdaptiveDecisionRecord, AdaptivePolicy, RegisteredModel, ShadowPredictionRecord
from .predict_pipeline import NoirPredictPredictor
from .statistical_evidence import evaluate_statistical_evidence


class AdaptiveDecisionArbiter:
    """Computes adaptive vs deterministic continuation decisions without ever weakening safety controls."""

    def __init__(self, predictor: Optional[NoirPredictPredictor] = None):
        self.predictor = predictor or NoirPredictPredictor()

    def decide(
        self,
        project,
        execution_outcome: str,
        attempt_number: int,
        max_attempts: int,
        consecutive_passes: int,
        failures_observed: int,
        environment: str = "development",
        safety_status: str = SafetyStatus.SAFE,
        cancellation_requested: bool = False,
        features: Optional[Dict[str, Any]] = None,
        policy: Optional[AdaptivePolicy] = None,
        attempts_independent: bool = True,
        anomaly_severity: Optional[float] = None,
        campaign=None,
        attempt=None,
        persist: bool = True,
    ) -> Dict[str, Any]:
        remaining_budget = max(0, int(max_attempts) - int(attempt_number))
        mode = policy.mode if policy else AdaptivePolicy.Mode.FIXED_BUDGET

        # 1. Hard Phase 7 / Phase 8 mandatory stopping rules (ML NEVER overrides these!)
        hard_stop = None
        hard_reason = ""
        if cancellation_requested or execution_outcome == "cancelled":
            hard_stop = DecisionAction.STOP_CANCELLED
            hard_reason = "Cancellation requested."
        elif safety_status == SafetyStatus.VIOLATED:
            hard_stop = DecisionAction.STOP_UNSAFE
            hard_reason = "Safety policy violation triggered mandatory stop."
        elif execution_outcome == "failed":
            hard_stop = DecisionAction.STOP_FAILURE
            hard_reason = "Assertion failure observed; adaptive early-stop overridden."
        elif execution_outcome != "passed":
            hard_stop = DecisionAction.STOP_EXECUTION_ERROR
            hard_reason = f"Infrastructure or execution error outcome '{execution_outcome}' prevents continuation."
        elif remaining_budget <= 0:
            hard_stop = DecisionAction.STOP_BUDGET_EXHAUSTED
            hard_reason = "Approved execution attempt budget is exhausted."

        stat_eval = evaluate_statistical_evidence(
            consecutive_passes=consecutive_passes,
            failures_observed=failures_observed,
            remaining_budget=remaining_budget,
            max_attempts=max_attempts,
            min_attempts=policy.min_attempts_before_early_stop if policy else 3,
            confidence_level=policy.confidence_level if policy else 0.95,
            max_acceptable_failure_risk=policy.max_acceptable_failure_risk if policy else 0.08,
            remaining_budget_risk_threshold=policy.remaining_budget_risk_threshold if policy else 0.20,
            attempts_independent=attempts_independent or not (policy.require_state_reset_for_early_stop if policy else True),
        )

        # Query ML prediction if mode is SHADOW or ML_ADAPTIVE
        pred_result: Dict[str, Any] = {
            "status": ShadowPredictionRecord.AvailabilityState.MODEL_UNAVAILABLE,
            "calibrated_probability": None,
            "model_version": "",
        }
        p_immediate: Optional[float] = None
        p_remaining: Optional[float] = None

        if mode in (AdaptivePolicy.Mode.SHADOW, AdaptivePolicy.Mode.ML_ADAPTIVE):
            target_model = policy.active_model if policy and policy.active_model else None
            pred_result = self.predictor.predict(
                project=project,
                features=features or {},
                model=target_model,
                environment=environment,
                allow_shadow_models=(mode == AdaptivePolicy.Mode.SHADOW),
                record_shadow=persist,
                campaign=campaign,
                attempt=attempt,
            )
            p_immediate = pred_result.get("calibrated_probability")
            if p_immediate is not None:
                p_remaining = round(1.0 - ((1.0 - float(p_immediate)) ** max(1, remaining_budget)), 6)

        recommended_action = DecisionAction.CONTINUE
        final_action = DecisionAction.CONTINUE
        override_applied = False
        override_reason = ""

        # Compute candidate adaptive recommendation strictly for passed + budget remaining
        if mode == AdaptivePolicy.Mode.STATISTICAL_ADAPTIVE:
            if stat_eval.eligible_for_early_stop:
                recommended_action = DecisionAction.STOP_SUFFICIENT_EVIDENCE
        elif mode == AdaptivePolicy.Mode.ML_ADAPTIVE:
            # Verify rollout gate, model freshness, availability, and anomaly veto
            max_age_days = policy.max_model_age_days if policy else 90
            target_model_obj = None
            if pred_result.get("model_id"):
                target_model_obj = RegisteredModel.objects.filter(pk=pred_result["model_id"]).first()
            model_fresh = bool(
                target_model_obj and (timezone.now() - target_model_obj.created_at) <= timedelta(days=max_age_days)
            )
            env_allowed = (
                not policy
                or not policy.approved_environments
                or environment in policy.approved_environments
            )
            stage_allowed = bool(
                policy
                and policy.rollout_stage
                in (
                    AdaptivePolicy.RolloutStage.NON_CRITICAL_SUITES,
                    AdaptivePolicy.RolloutStage.APPROVED_OPERATIONAL,
                )
            )
            anomaly_blocked = anomaly_severity is not None and float(anomaly_severity) >= 0.75

            if (
                pred_result.get("status") == ShadowPredictionRecord.AvailabilityState.AVAILABLE
                and p_immediate is not None
                and p_remaining is not None
                and model_fresh
                and env_allowed
                and not anomaly_blocked
                and attempt_number >= (policy.min_attempts_before_early_stop if policy else 3)
            ):
                max_imm = policy.max_acceptable_failure_risk if policy else 0.08
                max_rem = policy.remaining_budget_risk_threshold if policy else 0.20
                if p_immediate <= max_imm and p_remaining <= max_rem:
                    recommended_action = DecisionAction.STOP_SUFFICIENT_EVIDENCE
                    if not stage_allowed:
                        override_applied = True
                        override_reason = (
                            f"Policy rollout_stage={policy.rollout_stage if policy else 'none'} permits advisory recommendation only."
                        )
            elif anomaly_blocked:
                override_applied = True
                override_reason = f"Phase 14 Noir-Detect anomaly severity {anomaly_severity:.2f} blocked adaptive early stopping."

        if hard_stop is not None:
            if recommended_action != hard_stop and recommended_action != DecisionAction.CONTINUE:
                override_applied = True
                override_reason = hard_reason
            final_action = hard_stop
        elif mode in (AdaptivePolicy.Mode.FIXED_BUDGET, AdaptivePolicy.Mode.SHADOW):
            final_action = DecisionAction.CONTINUE
        elif mode == AdaptivePolicy.Mode.STATISTICAL_ADAPTIVE:
            final_action = recommended_action
        elif mode == AdaptivePolicy.Mode.ML_ADAPTIVE:
            final_action = DecisionAction.CONTINUE if override_applied else recommended_action

        explanation = {
            "mode": mode,
            "hard_stop_reason": hard_reason or None,
            "statistical_evidence": stat_eval.to_dict(),
            "prediction": {
                "status": pred_result.get("status"),
                "model_version": pred_result.get("model_version"),
                "p_immediate_failure": p_immediate,
                "p_remaining_budget_failure": p_remaining,
            },
            "anomaly_severity": anomaly_severity,
            "override_applied": override_applied,
            "override_reason": override_reason or None,
        }

        if persist:
            AdaptiveDecisionRecord.objects.create(
                project=project,
                campaign=campaign,
                attempt=attempt,
                policy=policy,
                mode=mode,
                recommended_action=recommended_action,
                final_action=final_action,
                override_applied=override_applied,
                override_reason=override_reason,
                p_immediate_failure=p_immediate,
                p_remaining_budget_failure=p_remaining,
                statistical_upper_risk_bound=stat_eval.upper_failure_rate_bound,
                remaining_budget=remaining_budget,
                model_version=str(pred_result.get("model_version") or ""),
                explanation=explanation,
            )

        return {
            "mode": mode,
            "recommended_action": recommended_action,
            "final_action": final_action,
            "override_applied": override_applied,
            "override_reason": override_reason,
            "p_immediate_failure": p_immediate,
            "p_remaining_budget_failure": p_remaining,
            "statistical_upper_risk_bound": stat_eval.upper_failure_rate_bound,
            "remaining_budget": remaining_budget,
            "model_version": pred_result.get("model_version"),
            "explanation": explanation,
        }

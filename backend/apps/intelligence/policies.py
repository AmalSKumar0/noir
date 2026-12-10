"""Noir-Policy: Centralized, deterministic execution and safety policy engine."""

from typing import Optional

from .contracts import (
    DecisionAction,
    ExecutionObservation,
    PolicyEvaluationResult,
    PredictionResponse,
    SafetyStatus,
)

MAX_APPROVED_BUDGET = 20


class NoirPolicyEngine:
    """Evaluates deterministic execution, safety, budget, and cancellation rules.

    Model recommendations can never override safety restrictions, approval checks,
    execution bounds, failure stopping, or cancellation requests.
    """

    def __init__(self, max_approved_budget: int = MAX_APPROVED_BUDGET):
        self.max_approved_budget = max_approved_budget

    def evaluate(
        self,
        observation: ExecutionObservation,
        prediction: Optional[PredictionResponse] = None,
    ) -> PolicyEvaluationResult:
        observation.validate()

        override_prevented = False
        if prediction is not None and prediction.recommended_action is not None:
            if (
                not prediction.available
                or prediction.recommended_action in DecisionAction.FUTURE_ROADMAP
                or prediction.recommended_action not in DecisionAction.ENABLED_PHASE_7
            ):
                override_prevented = True

        def _result(
            decision: str,
            reason: str,
            policy_name: str,
            rule_id: str,
            allow_continue: bool,
        ) -> PolicyEvaluationResult:
            nonlocal override_prevented
            if (
                prediction is not None
                and prediction.recommended_action is not None
                and prediction.recommended_action != decision
            ):
                override_prevented = True

            result = PolicyEvaluationResult(
                decision=decision,
                decision_reason=reason,
                triggered_policy=policy_name,
                policy_rule_id=rule_id,
                safety_status=observation.safety_status,
                allow_continue=allow_continue,
                must_stop=not allow_continue,
                remaining_budget=observation.remaining_budget,
                override_prevented=override_prevented,
            )
            result.validate()
            return result

        # 1. Never execute or continue an unapproved test.
        if not observation.is_approved:
            return _result(
                decision=DecisionAction.STOP_UNSAFE,
                reason="Test artifact is not approved for the requested draft revision or digest.",
                policy_name="Require Approved Regression Test",
                rule_id="POLICY_UNAPPROVED_TEST",
                allow_continue=False,
            )

        # 2. Never exceed approved execution budget parameters.
        if (
            observation.approved_budget < 1
            or observation.approved_budget > self.max_approved_budget
            or observation.attempt_number > observation.approved_budget
        ):
            return _result(
                decision=DecisionAction.STOP_UNSAFE,
                reason=(
                    f"Execution parameters exceed approved bounds "
                    f"(attempt {observation.attempt_number}, budget {observation.approved_budget}, "
                    f"max {self.max_approved_budget})."
                ),
                policy_name="Enforce Approved Budget Bounds",
                rule_id="POLICY_BUDGET_BOUNDS",
                allow_continue=False,
            )

        # 3. Stop immediately when safety restrictions are violated or unverified.
        if observation.safety_status != SafetyStatus.SAFE:
            detail = observation.safety_reason or f"Safety status is '{observation.safety_status}'."
            return _result(
                decision=DecisionAction.STOP_UNSAFE,
                reason=f"Safety restriction triggered: {detail}",
                policy_name="Enforce Safety Restrictions",
                rule_id="POLICY_SAFETY_RESTRICTION",
                allow_continue=False,
            )

        # 4. Stop immediately when cancellation is requested.
        if observation.cancellation_requested or observation.execution_outcome == "cancelled":
            return _result(
                decision=DecisionAction.STOP_CANCELLED,
                reason="Execution cancellation was requested.",
                policy_name="Stop On Cancellation",
                rule_id="POLICY_CANCELLATION_REQUESTED",
                allow_continue=False,
            )

        # 5. Stop immediately on runner, fixture, or environment errors.
        if observation.execution_outcome not in ("passed", "failed"):
            return _result(
                decision=DecisionAction.STOP_EXECUTION_ERROR,
                reason=(
                    f"Execution ended with non-assertion outcome '{observation.execution_outcome}' "
                    "(runner, fixture, or environment error)."
                ),
                policy_name="Stop On Execution Or Fixture Error",
                rule_id="POLICY_EXECUTION_ERROR",
                allow_continue=False,
            )

        # 6. Stop immediately on assertion failure.
        if observation.execution_outcome == "failed":
            return _result(
                decision=DecisionAction.STOP_FAILURE,
                reason="Approved assertion failed on this attempt; stopping immediately.",
                policy_name="Stop On Assertion Failure",
                rule_id="POLICY_ASSERTION_FAILURE",
                allow_continue=False,
            )

        # 7. Stop when the approved execution budget is exhausted.
        if observation.attempt_number >= observation.approved_budget:
            return _result(
                decision=DecisionAction.STOP_BUDGET_EXHAUSTED,
                reason=(
                    f"Completed all {observation.approved_budget} approved fixed-budget attempts "
                    "without assertion failure. A passing sequence alone does not prove reliability."
                ),
                policy_name="Stop On Budget Exhaustion",
                rule_id="POLICY_BUDGET_EXHAUSTED",
                allow_continue=False,
            )

        # 8. Continue successful execution within approved fixed budget.
        return _result(
            decision=DecisionAction.CONTINUE,
            reason=(
                f"Attempt {observation.attempt_number} of {observation.approved_budget} passed "
                f"within safety constraints; {observation.remaining_budget} attempt(s) remain."
            ),
            policy_name="Continue Fixed-Budget Execution",
            rule_id="POLICY_CONTINUE_FIXED_BUDGET",
            allow_continue=True,
        )

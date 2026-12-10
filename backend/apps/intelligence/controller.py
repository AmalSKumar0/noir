"""Deterministic local execution controller separating execution, intelligence, policy, and reporting."""

import hashlib
import logging
from typing import Optional

from django.db import IntegrityError, transaction

from apps.projects.models import RegressionExecution

from .contracts import (
    SCHEMA_VERSION,
    Capability,
    ContractValidationError,
    EngineMode,
    ExecutionObservation,
    FaultConfigurationContract,
    PredictionRequest,
    SafetyStatus,
    TelemetrySnapshot,
)
from .interfaces import (
    BaselineFeatureExtractor,
    DeterministicUnavailableProvider,
    FeatureExtractor,
    IntelligenceProviderRegistry,
    default_registry,
    validate_prediction_response,
)
from .models import ExecutionDecision
from .policies import NoirPolicyEngine
from .redaction import redact_sensitive
from .reporting import build_decision_explanation, build_legacy_compatible_fields

logger = logging.getLogger("apps.intelligence")


class DeterministicExecutionController:
    """Coordinates observation, provider query, Noir-Policy evaluation, explanation, and persistence."""

    def __init__(
        self,
        policy_engine: Optional[NoirPolicyEngine] = None,
        provider_registry: Optional[IntelligenceProviderRegistry] = None,
        feature_extractor: Optional[FeatureExtractor] = None,
    ):
        self.policy_engine = policy_engine or NoirPolicyEngine()
        self.provider_registry = provider_registry or default_registry
        self.feature_extractor = feature_extractor or BaselineFeatureExtractor()

    def _build_observation(
        self,
        project,
        regression_execution: RegressionExecution,
        max_attempts: int,
        safety_status: str,
        safety_reason: str,
        cancellation_requested: bool,
    ) -> ExecutionObservation:
        run = regression_execution.run
        approval = regression_execution.approval
        draft = approval.draft
        snapshot = approval.snapshot or {}

        expected_digest = hashlib.sha256((approval.source or "").encode()).hexdigest()
        is_approved = bool(approval.source and approval.digest == expected_digest and draft.pk)

        fault = draft.fault
        fault_config = FaultConfigurationContract(
            fault_type=fault.fault_type if fault else None,
            target=fault.target if fault else None,
            parameters=dict(fault.parameters or {}) if fault else {},
        )

        mapping = snapshot.get("mapping") or {}
        content = snapshot.get("content") or {}
        expected_behavior = redact_sensitive(
            content.get("assertion")
            or (f"{mapping.get('field')} == {mapping.get('expected')}" if "field" in mapping else ""),
            1000,
        )

        # Pytest regression runs currently record pass/fail/error + duration_ms without probe telemetry.
        telemetry = TelemetrySnapshot()

        return ExecutionObservation(
            project_id=project.pk,
            experiment_id=draft.fault_id,
            requirement_id=draft.requirement_id,
            test_id=run.suite_name,
            test_revision=approval.revision,
            run_id=run.pk,
            commit_sha=regression_execution.commit or run.commit or "0" * 40,
            environment=run.environment or "",
            series=run.series or "",
            dirty=bool(regression_execution.dirty),
            attempt_number=int(run.attempt),
            approved_budget=int(max_attempts),
            execution_outcome=run.status,
            expected_behavior=expected_behavior,
            observed_behavior=redact_sensitive(run.logs, 3000),
            execution_duration_ms=run.duration_ms,
            available_telemetry=telemetry,
            fault_configuration=fault_config,
            safety_status=safety_status,
            safety_reason=redact_sensitive(safety_reason, 500),
            is_approved=is_approved,
            cancellation_requested=bool(cancellation_requested),
            evidence_references=[f"run:{run.pk}", f"approval:{approval.pk}:r{approval.revision}"],
        )

    def evaluate_regression_execution(
        self,
        project,
        regression_execution: RegressionExecution,
        max_attempts: int,
        safety_status: str = SafetyStatus.SAFE,
        safety_reason: str = "",
        cancellation_requested: bool = False,
    ) -> ExecutionDecision:
        """Evaluate one recorded regression execution deterministically and persist the decision."""
        existing = ExecutionDecision.objects.filter(run=regression_execution.run).first()
        if existing is not None:
            return existing

        run = regression_execution.run
        attempt_rows = list(
            RegressionExecution.objects.filter(
                approval=regression_execution.approval,
                run__series=run.series,
                run__executor=run.executor,
                run__environment=run.environment,
                run__attempt__lte=run.attempt,
                commit=regression_execution.commit,
            )
            .order_by("run__attempt")
            .values("run_id", "run__attempt", "run__status", "run__duration_ms")[:20]
        )

        observation = self._build_observation(
            project=project,
            regression_execution=regression_execution,
            max_attempts=max_attempts,
            safety_status=safety_status,
            safety_reason=safety_reason,
            cancellation_requested=cancellation_requested,
        )
        observation.validate()

        feature_vector = self.feature_extractor.extract(observation)
        provider = self.provider_registry.get_provider(Capability.NOIR_PREDICT, project_id=project.pk)
        model_status = provider.model_status(project_id=project.pk)

        pred_request = PredictionRequest(
            capability=Capability.NOIR_PREDICT,
            project_id=project.pk,
            test_id=observation.test_id,
            test_revision=observation.test_revision,
            features=feature_vector.to_dict(),
            observation_summary={
                "attempt_number": observation.attempt_number,
                "approved_budget": observation.approved_budget,
                "execution_outcome": observation.execution_outcome,
            },
            offline_only=True,
        )

        fallback_provider = DeterministicUnavailableProvider(capability=Capability.NOIR_PREDICT)
        invalid_response_note = None
        try:
            raw_prediction = provider.predict(pred_request)
            prediction = validate_prediction_response(raw_prediction, Capability.NOIR_PREDICT)
        except (ContractValidationError, Exception) as exc:
            invalid_response_note = redact_sensitive(str(exc), 300)
            logger.warning(
                "Invalid intelligence response intercepted for project=%s run=%s: %s",
                project.pk,
                run.pk,
                invalid_response_note,
            )
            model_status = fallback_provider.model_status(project_id=project.pk)
            prediction = fallback_provider.predict(pred_request)

        policy_result = self.policy_engine.evaluate(observation, prediction=prediction)
        explanation = build_decision_explanation(
            observation=observation,
            policy_result=policy_result,
            model_status=model_status,
            attempt_rows=attempt_rows,
            approved_snapshot=regression_execution.approval.snapshot,
        )

        prediction_dict = prediction.to_dict()
        if invalid_response_note:
            prediction_dict["invalid_response_intercepted"] = True
            prediction_dict["intercept_reason"] = invalid_response_note

        try:
            with transaction.atomic():
                decision_record = ExecutionDecision.objects.create(
                    project=project,
                    run=run,
                    regression_execution=regression_execution,
                    schema_version=SCHEMA_VERSION,
                    engine_mode=EngineMode.DETERMINISTIC_LOCAL,
                    decision=policy_result.decision,
                    decision_reason=policy_result.decision_reason,
                    triggered_policy=policy_result.triggered_policy,
                    policy_rule_id=policy_result.policy_rule_id,
                    execution_outcome=observation.execution_outcome,
                    attempt_number=observation.attempt_number,
                    max_attempts=observation.approved_budget,
                    remaining_budget=policy_result.remaining_budget,
                    safety_status=policy_result.safety_status,
                    model_available=model_status.available,
                    model_version=model_status.model_version,
                    validation_status=model_status.validation_status,
                    observation_contract=observation.to_dict(),
                    prediction_contract=prediction_dict,
                    explanation=explanation.to_dict(),
                )
                if regression_execution.insight is None:
                    RegressionExecution.objects.filter(
                        pk=regression_execution.pk,
                        insight__isnull=True,
                    ).update(insight=build_legacy_compatible_fields(explanation))
        except IntegrityError:
            decision_record = ExecutionDecision.objects.get(run=run)

        logger.info(
            "Noir local controller decision=%s policy=%s project=%s run=%s attempt=%s/%s model_available=%s",
            decision_record.decision,
            decision_record.policy_rule_id,
            project.pk,
            run.pk,
            decision_record.attempt_number,
            decision_record.max_attempts,
            decision_record.model_available,
        )
        return decision_record

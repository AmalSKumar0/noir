"""Versioned, validated data contracts for the Noir Intelligence Engine."""

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

SCHEMA_VERSION = "1.0.0"


class ContractValidationError(ValueError):
    """Raised when an execution, prediction, or policy contract is invalid."""


class Capability:
    NOIR_PREDICT = "Noir-Predict"
    NOIR_DETECT = "Noir-Detect"
    NOIR_PLAN = "Noir-Plan"
    NOIR_DIAGNOSE = "Noir-Diagnose"
    NOIR_EXPLORE = "Noir-Explore"
    NOIR_POLICY = "Noir-Policy"
    NOIR_LEARN = "Noir-Learn"

    ALL = (
        NOIR_PREDICT,
        NOIR_DETECT,
        NOIR_PLAN,
        NOIR_DIAGNOSE,
        NOIR_EXPLORE,
        NOIR_POLICY,
        NOIR_LEARN,
    )


class EngineMode:
    DETERMINISTIC_LOCAL = "deterministic_local_policy"


class DecisionAction:
    # Phase 7 active deterministic decisions
    CONTINUE = "CONTINUE"
    STOP_FAILURE = "STOP_FAILURE"
    STOP_EXECUTION_ERROR = "STOP_EXECUTION_ERROR"
    STOP_BUDGET_EXHAUSTED = "STOP_BUDGET_EXHAUSTED"
    STOP_UNSAFE = "STOP_UNSAFE"
    STOP_CANCELLED = "STOP_CANCELLED"

    # Accommodated future roadmap decisions (disabled in Phase 7)
    NEXT_TEST = "NEXT_TEST"
    STOP_SUFFICIENT_EVIDENCE = "STOP_SUFFICIENT_EVIDENCE"
    EXPLORE_FAULT_PARAMETER = "EXPLORE_FAULT_PARAMETER"
    RUN_DIAGNOSTIC_TEST = "RUN_DIAGNOSTIC_TEST"

    ENABLED_PHASE_7 = (
        CONTINUE,
        STOP_FAILURE,
        STOP_EXECUTION_ERROR,
        STOP_BUDGET_EXHAUSTED,
        STOP_UNSAFE,
        STOP_CANCELLED,
    )

    FUTURE_ROADMAP = (
        NEXT_TEST,
        STOP_SUFFICIENT_EVIDENCE,
        EXPLORE_FAULT_PARAMETER,
        RUN_DIAGNOSTIC_TEST,
    )

    ALL = ENABLED_PHASE_7 + FUTURE_ROADMAP


class SafetyStatus:
    SAFE = "safe"
    VIOLATED = "violated"
    RESTRICTED = "restricted"
    UNKNOWN = "unknown"

    ALL = (SAFE, VIOLATED, RESTRICTED, UNKNOWN)


class ValidationStatus:
    UNAVAILABLE = "unavailable"
    UNTRAINED = "untrained"
    VALIDATED = "validated"
    REJECTED = "rejected"
    ROLLED_BACK = "rolled_back"

    ALL = (UNAVAILABLE, UNTRAINED, VALIDATED, REJECTED, ROLLED_BACK)


VALID_OUTCOMES = ("passed", "failed", "error", "skipped", "cancelled")

TELEMETRY_FIELDS = (
    "latency_ms",
    "availability_percent",
    "error_rate_percent",
    "cpu_percent",
    "memory_mb",
)


@dataclass(frozen=True)
class TelemetrySnapshot:
    """Represents collected vs unavailable telemetry without fabricating missing values."""

    latency_ms: Optional[float] = None
    availability_percent: Optional[float] = None
    error_rate_percent: Optional[float] = None
    cpu_percent: Optional[float] = None
    memory_mb: Optional[float] = None
    schema_version: str = SCHEMA_VERSION

    @property
    def collected_fields(self) -> List[str]:
        return [name for name in TELEMETRY_FIELDS if getattr(self, name) is not None]

    @property
    def unavailable_fields(self) -> List[str]:
        return [name for name in TELEMETRY_FIELDS if getattr(self, name) is None]

    @property
    def collection_status(self) -> str:
        collected = len(self.collected_fields)
        if collected == 0:
            return "unavailable"
        if collected == len(TELEMETRY_FIELDS):
            return "available"
        return "partial"

    def validate(self) -> None:
        for name in TELEMETRY_FIELDS:
            val = getattr(self, name)
            if val is not None and (isinstance(val, bool) or not isinstance(val, (int, float))):
                raise ContractValidationError(f"Telemetry field '{name}' must be numeric or null.")
            if val is not None and val < 0:
                raise ContractValidationError(f"Telemetry field '{name}' cannot be negative.")
        if self.availability_percent is not None and self.availability_percent > 100:
            raise ContractValidationError("availability_percent must be <= 100.")
        if self.error_rate_percent is not None and self.error_rate_percent > 100:
            raise ContractValidationError("error_rate_percent must be <= 100.")

    def to_dict(self) -> Dict[str, Any]:
        self.validate()
        return {
            "schema_version": self.schema_version,
            "collection_status": self.collection_status,
            "collected_fields": self.collected_fields,
            "unavailable_fields": self.unavailable_fields,
            "measurements": {name: getattr(self, name) for name in TELEMETRY_FIELDS},
        }


@dataclass(frozen=True)
class FaultConfigurationContract:
    """Describes the associated fault configuration if an experiment context exists."""

    fault_type: Optional[str] = None
    target: Optional[str] = None
    parameters: Dict[str, Any] = field(default_factory=dict)

    @property
    def configured(self) -> bool:
        return bool(self.fault_type)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "configured": self.configured,
            "fault_type": self.fault_type,
            "target": self.target,
            "parameters": dict(self.parameters or {}),
        }


@dataclass(frozen=True)
class ExecutionObservation:
    """Normalized observation contract produced by the execution/observation layer."""

    project_id: int
    test_id: str
    test_revision: int
    commit_sha: str
    environment: str
    attempt_number: int
    approved_budget: int
    execution_outcome: str
    expected_behavior: str
    observed_behavior: str
    execution_duration_ms: Optional[int]
    available_telemetry: TelemetrySnapshot
    fault_configuration: FaultConfigurationContract
    experiment_id: Optional[int] = None
    requirement_id: Optional[int] = None
    run_id: Optional[int] = None
    series: str = ""
    dirty: bool = False
    safety_status: str = SafetyStatus.SAFE
    safety_reason: str = ""
    is_approved: bool = True
    cancellation_requested: bool = False
    evidence_references: List[str] = field(default_factory=list)
    schema_version: str = SCHEMA_VERSION

    @property
    def remaining_budget(self) -> int:
        return max(0, self.approved_budget - self.attempt_number)

    def validate(self) -> None:
        if not isinstance(self.project_id, int) or self.project_id < 1:
            raise ContractValidationError("project_id must be a positive integer.")
        if not self.test_id or not isinstance(self.test_id, str):
            raise ContractValidationError("test_id must be a non-empty string.")
        if not isinstance(self.test_revision, int) or self.test_revision < 1:
            raise ContractValidationError("test_revision must be a positive integer.")
        if not self.commit_sha or not isinstance(self.commit_sha, str):
            raise ContractValidationError("commit_sha must be a non-empty string.")
        if not isinstance(self.attempt_number, int) or self.attempt_number < 1:
            raise ContractValidationError("attempt_number must be >= 1.")
        if not isinstance(self.approved_budget, int) or self.approved_budget < 1:
            raise ContractValidationError("approved_budget must be >= 1.")
        if self.execution_outcome not in VALID_OUTCOMES:
            raise ContractValidationError(f"Unsupported execution_outcome '{self.execution_outcome}'.")
        if self.safety_status not in SafetyStatus.ALL:
            raise ContractValidationError(f"Unsupported safety_status '{self.safety_status}'.")
        if self.execution_duration_ms is not None and (
            isinstance(self.execution_duration_ms, bool) or not isinstance(self.execution_duration_ms, int) or self.execution_duration_ms < 0
        ):
            raise ContractValidationError("execution_duration_ms must be a non-negative integer or null.")
        self.available_telemetry.validate()

    def to_dict(self) -> Dict[str, Any]:
        self.validate()
        return {
            "schema_version": self.schema_version,
            "project_id": self.project_id,
            "experiment_id": self.experiment_id,
            "requirement_id": self.requirement_id,
            "test_id": self.test_id,
            "test_revision": self.test_revision,
            "run_id": self.run_id,
            "commit_sha": self.commit_sha,
            "environment": self.environment,
            "series": self.series,
            "dirty": self.dirty,
            "attempt_number": self.attempt_number,
            "approved_budget": self.approved_budget,
            "remaining_execution_budget": self.remaining_budget,
            "execution_outcome": self.execution_outcome,
            "expected_behavior": self.expected_behavior,
            "observed_behavior": self.observed_behavior,
            "execution_duration_ms": self.execution_duration_ms,
            "available_telemetry": self.available_telemetry.to_dict(),
            "fault_configuration": self.fault_configuration.to_dict(),
            "safety_status": self.safety_status,
            "safety_reason": self.safety_reason,
            "is_approved": self.is_approved,
            "cancellation_requested": self.cancellation_requested,
            "evidence_references": list(self.evidence_references),
        }


@dataclass(frozen=True)
class ModelAvailabilityStatus:
    """Explicit representation of ML model readiness and lifecycle metadata."""

    capability: str
    available: bool = False
    model_version: Optional[str] = None
    validation_status: str = ValidationStatus.UNAVAILABLE
    provider_name: str = "noir-deterministic-local"
    project_id: Optional[int] = None
    training_samples_count: int = 0
    rollback_version: Optional[str] = None
    reason: str = "No trained and validated ML model is available."
    schema_version: str = SCHEMA_VERSION

    def validate(self) -> None:
        if self.capability not in Capability.ALL:
            raise ContractValidationError(f"Unknown capability '{self.capability}'.")
        if self.validation_status not in ValidationStatus.ALL:
            raise ContractValidationError(f"Unknown validation_status '{self.validation_status}'.")
        if not self.available and self.model_version is not None:
            raise ContractValidationError("Unavailable model status must have model_version=None.")
        if self.available and (not self.model_version or self.validation_status != ValidationStatus.VALIDATED):
            raise ContractValidationError("Available model status requires validated status and non-empty model_version.")

    def to_dict(self) -> Dict[str, Any]:
        self.validate()
        return asdict(self)


@dataclass(frozen=True)
class PredictionRequest:
    """Structured prediction input sent from controller to an intelligence provider."""

    capability: str
    project_id: int
    test_id: str
    test_revision: int
    features: Dict[str, Any]
    observation_summary: Dict[str, Any]
    offline_only: bool = True
    schema_version: str = SCHEMA_VERSION

    def validate(self) -> None:
        if self.capability not in Capability.ALL:
            raise ContractValidationError(f"Unknown capability '{self.capability}'.")
        if self.project_id < 1 or self.test_revision < 1 or not self.test_id:
            raise ContractValidationError("PredictionRequest requires valid project_id, test_id, and test_revision.")

    def to_dict(self) -> Dict[str, Any]:
        self.validate()
        return asdict(self)


@dataclass(frozen=True)
class PredictionResponse:
    """Structured prediction output; unavailable fields remain explicitly null."""

    capability: str
    available: bool = False
    model_version: Optional[str] = None
    validation_status: str = ValidationStatus.UNAVAILABLE
    recommended_action: Optional[str] = None
    failure_probability: Optional[float] = None
    uncertainty: Optional[float] = None
    predicted_outcome: Optional[str] = None
    reason: str = "No trained and validated ML model is available."
    schema_version: str = SCHEMA_VERSION

    def validate(self) -> None:
        if self.capability not in Capability.ALL:
            raise ContractValidationError(f"Unknown capability '{self.capability}'.")
        if self.validation_status not in ValidationStatus.ALL:
            raise ContractValidationError(f"Unknown validation_status '{self.validation_status}'.")
        if self.recommended_action is not None and self.recommended_action not in DecisionAction.ALL:
            raise ContractValidationError(f"Unsupported recommended_action '{self.recommended_action}'.")
        if not self.available:
            if any(
                val is not None
                for val in (self.model_version, self.failure_probability, self.uncertainty, self.predicted_outcome)
            ):
                raise ContractValidationError("Unavailable PredictionResponse must not fabricate scores or model versions.")
        else:
            if not self.model_version or self.validation_status != ValidationStatus.VALIDATED:
                raise ContractValidationError("Available PredictionResponse requires a validated model_version.")
            if self.failure_probability is not None:
                if isinstance(self.failure_probability, bool) or not (0.0 <= float(self.failure_probability) <= 1.0):
                    raise ContractValidationError("failure_probability must be between 0.0 and 1.0.")
            if self.uncertainty is not None:
                if isinstance(self.uncertainty, bool) or not (0.0 <= float(self.uncertainty) <= 1.0):
                    raise ContractValidationError("uncertainty must be between 0.0 and 1.0.")

    def to_dict(self) -> Dict[str, Any]:
        self.validate()
        return asdict(self)


@dataclass(frozen=True)
class PolicyEvaluationResult:
    """Outcome of Noir-Policy deterministic authorization & stopping rules."""

    decision: str
    decision_reason: str
    triggered_policy: str
    policy_rule_id: str
    safety_status: str
    allow_continue: bool
    must_stop: bool
    remaining_budget: int
    override_prevented: bool = False
    schema_version: str = SCHEMA_VERSION

    def validate(self) -> None:
        if self.decision not in DecisionAction.ENABLED_PHASE_7:
            raise ContractValidationError(f"Decision '{self.decision}' is not enabled in Phase 7.")
        if self.allow_continue == self.must_stop:
            raise ContractValidationError("allow_continue and must_stop must be mutually exclusive.")
        if self.decision == DecisionAction.CONTINUE and not self.allow_continue:
            raise ContractValidationError("CONTINUE decision requires allow_continue=True.")
        if self.decision != DecisionAction.CONTINUE and not self.must_stop:
            raise ContractValidationError("STOP_* decisions require must_stop=True.")

    def to_dict(self) -> Dict[str, Any]:
        self.validate()
        return asdict(self)


@dataclass(frozen=True)
class DecisionExplanation:
    """Explainable, evidence-backed report for one deterministic controller step."""

    what_was_tested: str
    what_was_observed: str
    decision: str
    decision_reason: str
    triggered_policy: str
    attempts_executed: int
    attempts_remaining: int
    supporting_run_ids: List[int]
    evidence_references: List[str]
    observed_facts: List[str]
    suspected_causes: List[str]
    uncertainties: List[str]
    next_check: str
    engine_mode: str = EngineMode.DETERMINISTIC_LOCAL
    model_available: bool = False
    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

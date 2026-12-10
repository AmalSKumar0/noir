"""Extensible interfaces for future ML models, feature extraction, and lifecycle management."""

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .contracts import (
    SCHEMA_VERSION,
    Capability,
    ContractValidationError,
    ExecutionObservation,
    ModelAvailabilityStatus,
    PredictionRequest,
    PredictionResponse,
    ValidationStatus,
)


@dataclass(frozen=True)
class FeatureVector:
    """Structured feature vector with explicit missing-feature tracking."""

    features: Dict[str, Any]
    unavailable_features: List[str] = field(default_factory=list)
    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class FeatureExtractor(ABC):
    """Interface for transforming ExecutionObservation history into ML-ready features."""

    @abstractmethod
    def extract(
        self,
        observation: ExecutionObservation,
        history: Sequence[ExecutionObservation] = (),
    ) -> FeatureVector:
        """Extract features strictly from observed execution and telemetry records."""


class BaselineFeatureExtractor(FeatureExtractor):
    """Deterministic feature extractor using only actually collected measurements."""

    def extract(
        self,
        observation: ExecutionObservation,
        history: Sequence[ExecutionObservation] = (),
    ) -> FeatureVector:
        telemetry = observation.available_telemetry
        prior = list(history)
        prior_failures = sum(1 for item in prior if item.execution_outcome == "failed")
        prior_errors = sum(1 for item in prior if item.execution_outcome == "error")

        features: Dict[str, Any] = {
            "attempt_number": observation.attempt_number,
            "approved_budget": observation.approved_budget,
            "remaining_budget": observation.remaining_budget,
            "execution_duration_ms": observation.execution_duration_ms,
            "dirty": observation.dirty,
            "prior_attempts_count": len(prior),
            "prior_failures_count": prior_failures,
            "prior_errors_count": prior_errors,
            "fault_configured": observation.fault_configuration.configured,
            "fault_type": observation.fault_configuration.fault_type,
            "telemetry_latency_ms": telemetry.latency_ms,
            "telemetry_availability_percent": telemetry.availability_percent,
            "telemetry_error_rate_percent": telemetry.error_rate_percent,
            "telemetry_cpu_percent": telemetry.cpu_percent,
            "telemetry_memory_mb": telemetry.memory_mb,
        }
        unavailable = [f"telemetry_{name}" for name in telemetry.unavailable_fields]
        if observation.execution_duration_ms is None:
            unavailable.append("execution_duration_ms")
        return FeatureVector(features=features, unavailable_features=unavailable)


@dataclass(frozen=True)
class ModelLifecycleDescriptor:
    """Contract for Noir-Learn model versioning, validation, and rollback metadata."""

    capability: str
    project_id: Optional[int]
    model_version: str
    validation_status: str
    artifact_digest: str
    training_sample_count: int
    evaluation_metrics: Dict[str, float] = field(default_factory=dict)
    rollback_version: Optional[str] = None
    offline_ready: bool = False
    schema_version: str = SCHEMA_VERSION


@dataclass(frozen=True)
class TrainingDataRecord:
    """Contract for Phase 10 Noir Lab training dataset generation."""

    project_id: int
    run_id: Optional[int]
    test_id: str
    test_revision: int
    commit_sha: str
    environment: str
    features: Dict[str, Any]
    unavailable_features: List[str]
    outcome_label: str
    collected_at: str
    schema_version: str = SCHEMA_VERSION


class IntelligenceProvider(ABC):
    """Stable interface implemented by local deterministic or future ML models."""

    capability: str
    provider_name: str

    @abstractmethod
    def model_status(self, project_id: Optional[int] = None) -> ModelAvailabilityStatus:
        """Return availability and validation status of the underlying model."""

    @abstractmethod
    def predict(self, request: PredictionRequest) -> PredictionResponse:
        """Produce a structured PredictionResponse without executing commands."""


class DeterministicUnavailableProvider(IntelligenceProvider):
    """Explicitly reports that no trained/validated ML model is available."""

    def __init__(
        self,
        capability: str = Capability.NOIR_PREDICT,
        provider_name: str = "noir-deterministic-local",
    ):
        self.capability = capability
        self.provider_name = provider_name

    def model_status(self, project_id: Optional[int] = None) -> ModelAvailabilityStatus:
        return ModelAvailabilityStatus(
            capability=self.capability,
            available=False,
            model_version=None,
            validation_status=ValidationStatus.UNAVAILABLE,
            provider_name=self.provider_name,
            project_id=project_id,
            training_samples_count=0,
            rollback_version=None,
            reason=(
                f"No trained and validated ML model exists for {self.capability}. "
                "Operating with deterministic local policies."
            ),
        )

    def predict(self, request: PredictionRequest) -> PredictionResponse:
        request.validate()
        return PredictionResponse(
            capability=self.capability,
            available=False,
            model_version=None,
            validation_status=ValidationStatus.UNAVAILABLE,
            recommended_action=None,
            failure_probability=None,
            uncertainty=None,
            predicted_outcome=None,
            reason=(
                f"{self.capability} ML prediction is unavailable; deterministic policy "
                "evaluation governs execution."
            ),
        )


def validate_prediction_response(raw: Any, expected_capability: str) -> PredictionResponse:
    """Validate an intelligence provider response, rejecting malformed or unsafe payloads."""
    if isinstance(raw, PredictionResponse):
        raw.validate()
        if raw.capability != expected_capability:
            raise ContractValidationError(
                f"Expected capability '{expected_capability}', got '{raw.capability}'."
            )
        return raw

    if not isinstance(raw, dict):
        raise ContractValidationError("Prediction response must be a JSON object or PredictionResponse.")

    required = {"capability", "available", "validation_status"}
    if not required.issubset(raw.keys()):
        raise ContractValidationError("Prediction response missing required fields.")

    if not isinstance(raw["available"], bool):
        raise ContractValidationError("Prediction response 'available' field must be boolean.")

    response = PredictionResponse(
        schema_version=str(raw.get("schema_version") or SCHEMA_VERSION),
        capability=str(raw["capability"]),
        available=raw["available"],
        model_version=raw.get("model_version"),
        validation_status=str(raw["validation_status"]),
        recommended_action=raw.get("recommended_action"),
        failure_probability=raw.get("failure_probability"),
        uncertainty=raw.get("uncertainty"),
        predicted_outcome=raw.get("predicted_outcome"),
        reason=str(raw.get("reason") or ""),
    )
    response.validate()
    if response.capability != expected_capability:
        raise ContractValidationError(
            f"Expected capability '{expected_capability}', got '{response.capability}'."
        )
    return response


class IntelligenceProviderRegistry:
    """Selects global or project-specific intelligence providers with offline fallback."""

    def __init__(self):
        self._providers: Dict[Tuple[str, Optional[int]], IntelligenceProvider] = {}
        for cap in Capability.ALL:
            self._providers[(cap, None)] = DeterministicUnavailableProvider(capability=cap)

    def register(
        self,
        provider: IntelligenceProvider,
        project_id: Optional[int] = None,
    ) -> None:
        if provider.capability not in Capability.ALL:
            raise ContractValidationError(f"Unknown capability '{provider.capability}'.")
        self._providers[(provider.capability, project_id)] = provider

    def get_provider(
        self,
        capability: str,
        project_id: Optional[int] = None,
    ) -> IntelligenceProvider:
        if (capability, project_id) in self._providers:
            return self._providers[(capability, project_id)]
        if (capability, None) in self._providers:
            return self._providers[(capability, None)]
        return DeterministicUnavailableProvider(capability=capability)

    def engine_status_summary(self, project_id: Optional[int] = None) -> Dict[str, Any]:
        capabilities: Dict[str, Any] = {}
        any_ml_available = False
        for cap in Capability.ALL:
            if cap == Capability.NOIR_POLICY:
                capabilities[cap] = {
                    "capability": cap,
                    "available": True,
                    "mode": "deterministic_rules",
                    "model_version": None,
                    "validation_status": "deterministic_active",
                    "provider_name": "noir-policy-engine",
                    "reason": "Deterministic execution and safety policy engine is active.",
                }
                continue
            status = self.get_provider(cap, project_id=project_id).model_status(project_id=project_id)
            if status.available:
                any_ml_available = True
            capabilities[cap] = status.to_dict()

        return {
            "schema_version": SCHEMA_VERSION,
            "engine_mode": "deterministic_local_policy",
            "ml_model_available": any_ml_available,
            "external_ai_required": False,
            "capabilities": capabilities,
        }


default_registry = IntelligenceProviderRegistry()

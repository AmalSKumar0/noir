"""Database models for persisted Noir Intelligence Engine decisions."""

from django.db import models

from .contracts import SCHEMA_VERSION, EngineMode, SafetyStatus, ValidationStatus
from .reporting import build_legacy_compatible_fields


class ExecutionDecision(models.Model):
    """Persisted, auditable decision record produced by the local intelligence controller."""

    project = models.ForeignKey(
        "projects.Project",
        on_delete=models.CASCADE,
        related_name="intelligence_decisions",
    )
    run = models.OneToOneField(
        "projects.TestRun",
        on_delete=models.CASCADE,
        related_name="intelligence_decision",
    )
    regression_execution = models.OneToOneField(
        "projects.RegressionExecution",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="decision_record",
    )
    schema_version = models.CharField(max_length=32, default=SCHEMA_VERSION)
    engine_mode = models.CharField(max_length=64, default=EngineMode.DETERMINISTIC_LOCAL)
    decision = models.CharField(max_length=64, db_index=True)
    decision_reason = models.TextField()
    triggered_policy = models.CharField(max_length=128)
    policy_rule_id = models.CharField(max_length=128)
    execution_outcome = models.CharField(max_length=32)
    attempt_number = models.PositiveIntegerField()
    max_attempts = models.PositiveIntegerField()
    remaining_budget = models.PositiveIntegerField()
    safety_status = models.CharField(max_length=32, default=SafetyStatus.SAFE)
    model_available = models.BooleanField(default=False)
    model_version = models.CharField(max_length=64, null=True, blank=True)
    validation_status = models.CharField(max_length=32, default=ValidationStatus.UNAVAILABLE)
    observation_contract = models.JSONField(default=dict)
    prediction_contract = models.JSONField(default=dict)
    explanation = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["project", "created_at"]),
            models.Index(fields=["project", "decision"]),
        ]

    def __str__(self):
        return f"ExecutionDecision #{self.pk} ({self.decision} · run #{self.run_id})"

    def to_api_payload(self):
        explanation = self.explanation or {}
        run_ids = explanation.get("supporting_run_ids") or [self.run_id]
        possible_causes = explanation.get("suspected_causes") or []
        uncertainties = explanation.get("uncertainties") or []
        return {
            "id": self.pk,
            "run_id": self.run_id,
            "schema_version": self.schema_version,
            "engine_mode": self.engine_mode,
            "decision": self.decision,
            "decision_reason": self.decision_reason,
            "triggered_policy": self.triggered_policy,
            "policy_rule_id": self.policy_rule_id,
            "execution_outcome": self.execution_outcome,
            "attempt_number": self.attempt_number,
            "max_attempts": self.max_attempts,
            "remaining_budget": self.remaining_budget,
            "safety_status": self.safety_status,
            "model_available": self.model_available,
            "model_version": self.model_version,
            "validation_status": self.validation_status,
            "observation_contract": self.observation_contract,
            "prediction_contract": self.prediction_contract,
            "explanation": explanation,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            # Legacy-friendly summary fields for existing UI/CLI compatibility
            "observation": explanation.get("what_was_observed", ""),
            "possible_cause": (
                possible_causes[0]
                if possible_causes
                else "No failure observed; root-cause analysis not required."
            ),
            "uncertainty": " ".join(uncertainties),
            "next_check": explanation.get("next_check", ""),
            "run_ids": run_ids,
        }

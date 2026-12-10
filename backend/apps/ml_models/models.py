"""Persistent models for Phases 11-14: Noir-Predict, Model Registry, Adaptive Decisions, and Noir-Detect."""

import uuid

from django.db import models

from apps.accounts.models import User


class RegisteredModel(models.Model):
    class LifecycleState(models.TextChoices):
        REGISTERED = "REGISTERED", "Registered"
        VALIDATING = "VALIDATING", "Validating"
        VALIDATED = "VALIDATED", "Validated"
        VALIDATION_FAILED = "VALIDATION_FAILED", "Validation Failed"
        APPROVED = "APPROVED", "Approved"
        SHADOW_DEPLOYED = "SHADOW_DEPLOYED", "Shadow Deployed"
        ACTIVE = "ACTIVE", "Active"
        DEPRECATED = "DEPRECATED", "Deprecated"
        QUARANTINED = "QUARANTINED", "Quarantined"
        ARCHIVED = "ARCHIVED", "Archived"

    class CapabilityChoice(models.TextChoices):
        NOIR_PREDICT = "Noir-Predict", "Noir-Predict"
        NOIR_DETECT = "Noir-Detect", "Noir-Detect"

    model_uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="registered_models")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="created_models")
    capability = models.CharField(max_length=32, choices=CapabilityChoice.choices, default=CapabilityChoice.NOIR_PREDICT)
    name = models.CharField(max_length=120)
    version = models.PositiveIntegerField()
    algorithm = models.CharField(max_length=64, default="logistic_regression")
    lifecycle_state = models.CharField(
        max_length=24,
        choices=LifecycleState.choices,
        default=LifecycleState.REGISTERED,
        db_index=True,
    )
    is_champion = models.BooleanField(default=False, db_index=True)

    dataset_version = models.ForeignKey(
        "lab.LabDatasetVersion",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="trained_models",
    )
    feature_schema_version = models.CharField(max_length=32, default="1.0.0")
    training_config = models.JSONField(default=dict, blank=True)
    baseline_metrics = models.JSONField(default=dict, blank=True)
    validation_metrics = models.JSONField(default=dict, blank=True)
    calibration_metrics = models.JSONField(default=dict, blank=True)
    test_metrics = models.JSONField(default=dict, blank=True)
    unseen_variant_metrics = models.JSONField(default=dict, blank=True)

    artifact_json = models.JSONField(default=dict, blank=True)
    artifact_sha256 = models.CharField(max_length=64, blank=True, default="")
    quarantine_reason = models.TextField(blank=True, default="")

    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_models",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    deployed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-version", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["project", "capability", "name", "version"],
                name="uniq_registered_model_version",
            )
        ]

    @property
    def version_label(self) -> str:
        return f"{self.name}-v{self.version}"


class ModelPromotionEvent(models.Model):
    model = models.ForeignKey(RegisteredModel, on_delete=models.CASCADE, related_name="promotion_events")
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    from_state = models.CharField(max_length=24)
    to_state = models.CharField(max_length=24)
    reason = models.TextField(blank=True, default="")
    metrics_snapshot = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class ShadowPredictionRecord(models.Model):
    class AvailabilityState(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        MODEL_UNAVAILABLE = "MODEL_UNAVAILABLE", "Model Unavailable"
        MODEL_UNVALIDATED = "MODEL_UNVALIDATED", "Model Unvalidated"
        UNSUPPORTED_CONTEXT = "UNSUPPORTED_CONTEXT", "Unsupported Context"
        FEATURE_SCHEMA_MISMATCH = "FEATURE_SCHEMA_MISMATCH", "Feature Schema Mismatch"

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="shadow_predictions")
    registered_model = models.ForeignKey(
        RegisteredModel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shadow_predictions",
    )
    campaign = models.ForeignKey(
        "campaigns.TestingCampaign",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shadow_predictions",
    )
    attempt = models.ForeignKey(
        "campaigns.ExecutionAttempt",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shadow_predictions",
    )
    test_run = models.ForeignKey(
        "projects.TestRun",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shadow_predictions",
    )
    environment = models.CharField(max_length=120, default="development")
    status = models.CharField(max_length=32, choices=AvailabilityState.choices, default=AvailabilityState.MODEL_UNAVAILABLE)
    predicted_failure_probability = models.FloatField(null=True, blank=True)
    calibrated_probability = models.FloatField(null=True, blank=True)
    feature_vector = models.JSONField(default=dict, blank=True)
    top_feature_contributions = models.JSONField(default=list, blank=True)
    observed_outcome = models.IntegerField(null=True, blank=True)
    prediction_timestamp = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class ModelDriftReport(models.Model):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="drift_reports")
    registered_model = models.ForeignKey(RegisteredModel, on_delete=models.CASCADE, related_name="drift_reports")
    reference_dataset = models.ForeignKey(
        "lab.LabDatasetVersion",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="drift_reports",
    )
    sample_count = models.PositiveIntegerField(default=0)
    feature_psi_scores = models.JSONField(default=dict, blank=True)
    feature_ks_pvalues = models.JSONField(default=dict, blank=True)
    max_psi = models.FloatField(default=0.0)
    drift_detected = models.BooleanField(default=False)
    performance_metrics = models.JSONField(default=dict, blank=True)
    alert_level = models.CharField(max_length=24, default="none")
    recommendation = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class AdaptivePolicy(models.Model):
    class Mode(models.TextChoices):
        FIXED_BUDGET = "FIXED_BUDGET", "Fixed Budget"
        SHADOW = "SHADOW", "Shadow"
        STATISTICAL_ADAPTIVE = "STATISTICAL_ADAPTIVE", "Statistical Adaptive"
        ML_ADAPTIVE = "ML_ADAPTIVE", "ML Adaptive"

    class RolloutStage(models.TextChoices):
        OFFLINE_EVALUATION = "OFFLINE_EVALUATION", "Offline Evaluation"
        SHADOW_ONLY = "SHADOW_ONLY", "Shadow Only"
        HUMAN_APPROVAL = "HUMAN_APPROVAL", "Human Approval Required"
        NON_CRITICAL_SUITES = "NON_CRITICAL_SUITES", "Non-Critical Suites Only"
        APPROVED_OPERATIONAL = "APPROVED_OPERATIONAL", "Approved Operational Scope"

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="adaptive_policies")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="adaptive_policies")
    name = models.CharField(max_length=120)
    mode = models.CharField(max_length=32, choices=Mode.choices, default=Mode.FIXED_BUDGET)
    rollout_stage = models.CharField(
        max_length=32,
        choices=RolloutStage.choices,
        default=RolloutStage.OFFLINE_EVALUATION,
    )
    approved_environments = models.JSONField(default=list, blank=True)
    confidence_level = models.FloatField(default=0.95)
    max_acceptable_failure_risk = models.FloatField(default=0.08)
    remaining_budget_risk_threshold = models.FloatField(default=0.20)
    min_attempts_before_early_stop = models.PositiveIntegerField(default=3)
    require_state_reset_for_early_stop = models.BooleanField(default=True)
    max_model_age_days = models.PositiveIntegerField(default=90)
    active_model = models.ForeignKey(
        RegisteredModel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="adaptive_policies",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class AdaptiveDecisionRecord(models.Model):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="adaptive_decisions")
    campaign = models.ForeignKey(
        "campaigns.TestingCampaign",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="adaptive_decisions",
    )
    attempt = models.ForeignKey(
        "campaigns.ExecutionAttempt",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="adaptive_decisions",
    )
    policy = models.ForeignKey(AdaptivePolicy, on_delete=models.SET_NULL, null=True, blank=True)
    mode = models.CharField(max_length=32, default=AdaptivePolicy.Mode.FIXED_BUDGET)
    recommended_action = models.CharField(max_length=40)
    final_action = models.CharField(max_length=40)
    override_applied = models.BooleanField(default=False)
    override_reason = models.TextField(blank=True, default="")
    p_immediate_failure = models.FloatField(null=True, blank=True)
    p_remaining_budget_failure = models.FloatField(null=True, blank=True)
    statistical_upper_risk_bound = models.FloatField(null=True, blank=True)
    remaining_budget = models.PositiveIntegerField(default=0)
    model_version = models.CharField(max_length=120, blank=True, default="")
    explanation = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class AdaptiveSimulationResult(models.Model):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="adaptive_simulations")
    dataset_version = models.ForeignKey(
        "lab.LabDatasetVersion",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="adaptive_simulations",
    )
    policy = models.ForeignKey(AdaptivePolicy, on_delete=models.SET_NULL, null=True, blank=True)
    registered_model = models.ForeignKey(RegisteredModel, on_delete=models.SET_NULL, null=True, blank=True)
    sequences_evaluated = models.PositiveIntegerField(default=0)
    baseline_total_attempts = models.PositiveIntegerField(default=0)
    adaptive_total_attempts = models.PositiveIntegerField(default=0)
    attempts_saved = models.IntegerField(default=0)
    savings_percent = models.FloatField(default=0.0)
    failures_missed = models.PositiveIntegerField(default=0)
    missed_failure_rate = models.FloatField(default=0.0)
    passed_acceptance = models.BooleanField(default=False)
    summary = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class AnomalyBaseline(models.Model):
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="anomaly_baselines")
    environment = models.CharField(max_length=120, default="lab-local")
    scenario_or_test_id = models.CharField(max_length=255)
    workload_profile = models.CharField(max_length=64, default="steady")
    fault_type = models.CharField(max_length=64, default="none")
    sample_count = models.PositiveIntegerField(default=0)
    metric_stats = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["project", "environment", "scenario_or_test_id", "workload_profile", "fault_type"],
                name="uniq_anomaly_baseline_context",
            )
        ]


class AnomalyEvent(models.Model):
    class Status(models.TextChoices):
        DETECTED = "DETECTED", "Detected"
        ONGOING = "ONGOING", "Ongoing"
        ACKNOWLEDGED = "ACKNOWLEDGED", "Acknowledged"
        RESOLVED = "RESOLVED", "Resolved"
        DISMISSED = "DISMISSED", "Dismissed"

    class Severity(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"

    event_uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="anomaly_events")
    test_run = models.ForeignKey(
        "projects.TestRun",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="anomaly_events",
    )
    campaign = models.ForeignKey(
        "campaigns.TestingCampaign",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="anomaly_events",
    )
    registered_model = models.ForeignKey(
        RegisteredModel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="anomaly_events",
    )
    environment = models.CharField(max_length=120, default="development")
    test_id = models.CharField(max_length=255)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.DETECTED, db_index=True)
    detection_method = models.CharField(max_length=32, default="hybrid")
    anomaly_type = models.CharField(max_length=64, default="multivariate_novelty")
    severity_score = models.FloatField(default=0.0)
    severity_label = models.CharField(max_length=16, choices=Severity.choices, default=Severity.LOW)
    expected_during_fault = models.BooleanField(default=False)
    observed_metrics = models.JSONField(default=dict, blank=True)
    baseline_context = models.JSONField(default=dict, blank=True)
    explanation = models.JSONField(default=dict, blank=True)
    occurrence_count = models.PositiveIntegerField(default=1)
    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-last_seen_at", "-id"]

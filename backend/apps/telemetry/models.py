"""Database models for structured telemetry, observation windows, baselines, logs, and dataset exports."""

import uuid

from django.db import models

from apps.accounts.models import User

from .contracts import FEATURE_SCHEMA_VERSION, TELEMETRY_SCHEMA_VERSION


class TelemetryObservation(models.Model):
    """Normalized raw telemetry observation separated from execution tables."""

    observation_uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    idempotency_key = models.CharField(max_length=128, blank=True, default="", db_index=True)
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="telemetry_observations")
    campaign = models.ForeignKey(
        "campaigns.TestingCampaign", on_delete=models.CASCADE, null=True, blank=True, related_name="telemetry_observations"
    )
    attempt = models.ForeignKey(
        "campaigns.ExecutionAttempt", on_delete=models.CASCADE, null=True, blank=True, related_name="telemetry_observations"
    )
    run = models.ForeignKey(
        "projects.TestRun", on_delete=models.CASCADE, null=True, blank=True, related_name="telemetry_observations"
    )
    fault_injection = models.ForeignKey(
        "projects.FaultInjection", on_delete=models.CASCADE, null=True, blank=True, related_name="telemetry_observations"
    )

    metric_name = models.CharField(max_length=120, db_index=True)
    numeric_value = models.FloatField(null=True, blank=True)
    structured_value = models.JSONField(null=True, blank=True)
    unit = models.CharField(max_length=32, default="count")
    event_timestamp = models.DateTimeField(db_index=True)
    ingested_at = models.DateTimeField(auto_now_add=True)

    source = models.CharField(max_length=80, default="noir_cli")
    target_component = models.CharField(max_length=120, blank=True, default="")
    window = models.CharField(max_length=32, default="execution", db_index=True)
    collection_method = models.CharField(max_length=80, default="direct_ingest")
    attributes = models.JSONField(default=dict, blank=True)
    quality_status = models.CharField(max_length=32, default="MEASURED", db_index=True)
    quality_notes = models.CharField(max_length=500, blank=True, default="")
    schema_version = models.CharField(max_length=32, default=TELEMETRY_SCHEMA_VERSION)

    class Meta:
        ordering = ["event_timestamp", "id"]
        indexes = [
            models.Index(fields=["project", "run", "window"]),
            models.Index(fields=["project", "campaign", "metric_name"]),
            models.Index(fields=["project", "event_timestamp"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["project", "idempotency_key"],
                condition=~models.Q(idempotency_key=""),
                name="unique_telemetry_idempotency",
            ),
        ]


class ObservationWindowRecord(models.Model):
    """Explicit observation window summary (baseline, fault_activation, during_fault, recovery, post_recovery)."""

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="observation_windows")
    campaign = models.ForeignKey(
        "campaigns.TestingCampaign", on_delete=models.CASCADE, null=True, blank=True, related_name="observation_windows"
    )
    attempt = models.ForeignKey(
        "campaigns.ExecutionAttempt", on_delete=models.CASCADE, null=True, blank=True, related_name="observation_windows"
    )
    run = models.ForeignKey(
        "projects.TestRun", on_delete=models.CASCADE, null=True, blank=True, related_name="observation_windows"
    )
    fault_injection = models.ForeignKey(
        "projects.FaultInjection", on_delete=models.CASCADE, null=True, blank=True, related_name="observation_windows"
    )

    window_name = models.CharField(max_length=32, db_index=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    sample_count = models.PositiveIntegerField(default=0)
    completeness = models.CharField(max_length=24, default="unavailable")
    metrics_summary = models.JSONField(default=dict, blank=True)
    data_quality = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [
            models.Index(fields=["project", "run", "window_name"]),
        ]


class ExecutionTelemetrySummary(models.Model):
    """Structured execution-level telemetry summary linked to a TestRun and optional Campaign/Attempt."""

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="telemetry_summaries")
    run = models.OneToOneField("projects.TestRun", on_delete=models.CASCADE, related_name="telemetry_summary")
    campaign = models.ForeignKey(
        "campaigns.TestingCampaign", on_delete=models.SET_NULL, null=True, blank=True, related_name="telemetry_summaries"
    )
    attempt = models.OneToOneField(
        "campaigns.ExecutionAttempt", on_delete=models.SET_NULL, null=True, blank=True, related_name="telemetry_summary"
    )
    fault_injection = models.ForeignKey(
        "projects.FaultInjection", on_delete=models.SET_NULL, null=True, blank=True, related_name="telemetry_summaries"
    )

    test_id = models.CharField(max_length=255)
    test_revision = models.PositiveIntegerField(default=1)
    attempt_number = models.PositiveIntegerField(default=1)
    runner_id = models.CharField(max_length=128, blank=True, default="")
    commit_sha = models.CharField(max_length=64, blank=True, default="")
    environment = models.CharField(max_length=120, blank=True, default="")

    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    duration_ms = models.PositiveIntegerField(null=True, blank=True)

    assertion_outcome = models.CharField(max_length=32, default="passed")
    expected_behavior = models.TextField(blank=True, default="")
    observed_behavior = models.TextField(blank=True, default="")
    failure_classification = models.CharField(max_length=64, blank=True, default="")
    runner_error = models.TextField(blank=True, default="")
    fixture_error = models.TextField(blank=True, default="")
    timeout_occurred = models.BooleanField(default=False)
    retry_count = models.PositiveIntegerField(default=0)
    cancellation_status = models.CharField(max_length=32, default="none")
    cleanup_status = models.CharField(max_length=32, default="not_needed")

    http_metrics = models.JSONField(default=dict, blank=True)
    system_metrics = models.JSONField(default=dict, blank=True)
    db_metrics = models.JSONField(default=dict, blank=True)
    dependency_metrics = models.JSONField(default=dict, blank=True)
    worker_metrics = models.JSONField(default=dict, blank=True)
    fault_telemetry = models.JSONField(default=dict, blank=True)
    unavailable_sources = models.JSONField(default=list, blank=True)
    quality_summary = models.JSONField(default=dict, blank=True)
    schema_version = models.CharField(max_length=32, default=TELEMETRY_SCHEMA_VERSION)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["project", "environment", "created_at"]),
            models.Index(fields=["project", "test_id", "created_at"]),
        ]


class TelemetryBaseline(models.Model):
    """Versioned contextual baseline for deterministic pre/post comparisons."""

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="telemetry_baselines")
    version = models.PositiveIntegerField(default=1)
    name = models.CharField(max_length=150)
    environment = models.CharField(max_length=120)
    commit_sha = models.CharField(max_length=64, blank=True, default="")
    target_component = models.CharField(max_length=120, blank=True, default="")
    workload_label = models.CharField(max_length=120, blank=True, default="")
    fault_type = models.CharField(max_length=50, blank=True, default="")
    sample_count = models.PositiveIntegerField(default=0)
    stats = models.JSONField(default=dict)
    source_run_ids = models.JSONField(default=list)
    data_quality = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class BaselineComparison(models.Model):
    """Deterministic comparison between an execution summary and a contextual baseline."""

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="baseline_comparisons")
    summary = models.ForeignKey(ExecutionTelemetrySummary, on_delete=models.CASCADE, related_name="comparisons")
    baseline = models.ForeignKey(TelemetryBaseline, on_delete=models.CASCADE, related_name="comparisons")
    compatible_context = models.BooleanField(default=True)
    incompatibility_reasons = models.JSONField(default=list, blank=True)
    deltas = models.JSONField(default=dict)
    computed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-computed_at", "-id"]


class StructuredLogEvent(models.Model):
    """Sanitized, correlated structured log events."""

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="structured_logs")
    run = models.ForeignKey("projects.TestRun", on_delete=models.CASCADE, null=True, blank=True, related_name="structured_logs")
    campaign = models.ForeignKey(
        "campaigns.TestingCampaign", on_delete=models.CASCADE, null=True, blank=True, related_name="structured_logs"
    )
    fault_injection = models.ForeignKey(
        "projects.FaultInjection", on_delete=models.CASCADE, null=True, blank=True, related_name="structured_logs"
    )
    timestamp = models.DateTimeField(db_index=True)
    ingested_at = models.DateTimeField(auto_now_add=True)
    severity = models.CharField(max_length=20, default="INFO", db_index=True)
    component = models.CharField(max_length=120, blank=True, default="")
    event_type = models.CharField(max_length=80, default="log")
    error_code = models.CharField(max_length=64, blank=True, default="")
    exception_type = models.CharField(max_length=120, blank=True, default="")
    message = models.TextField()
    trace_id = models.CharField(max_length=64, blank=True, default="", db_index=True)
    span_id = models.CharField(max_length=32, blank=True, default="")
    attributes = models.JSONField(default=dict, blank=True)
    schema_version = models.CharField(max_length=32, default=TELEMETRY_SCHEMA_VERSION)

    class Meta:
        ordering = ["timestamp", "id"]
        indexes = [
            models.Index(fields=["project", "run", "timestamp"]),
            models.Index(fields=["project", "severity", "timestamp"]),
        ]


class TelemetryDatasetExport(models.Model):
    """Manifest of an authorized, reproducible dataset export for future Noir Lab / ML training."""

    dataset_uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="dataset_exports")
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="telemetry_exports")
    export_format = models.CharField(max_length=16, default="jsonl")
    schema_version = models.CharField(max_length=32, default=TELEMETRY_SCHEMA_VERSION)
    feature_schema_version = models.CharField(max_length=32, default=FEATURE_SCHEMA_VERSION)
    time_range_start = models.DateTimeField(null=True, blank=True)
    time_range_end = models.DateTimeField(null=True, blank=True)
    inclusion_criteria = models.JSONField(default=dict)
    exclusion_criteria = models.JSONField(default=dict)
    source_run_ids = models.JSONField(default=list)
    record_count = models.PositiveIntegerField(default=0)
    digest_sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

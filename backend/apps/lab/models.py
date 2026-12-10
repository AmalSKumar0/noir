"""Database models for Noir Lab experimental runs and versioned, leakage-checked datasets."""

import uuid

from django.db import models

from apps.accounts.models import User

LABEL_SCHEMA_VERSION = "1.0.0"


class LabExperimentRun(models.Model):
    """One executed attempt inside a Noir Lab dataset-generation sequence."""

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="lab_runs")
    campaign = models.ForeignKey(
        "campaigns.TestingCampaign", on_delete=models.SET_NULL, null=True, blank=True, related_name="lab_runs"
    )
    test_run = models.OneToOneField("projects.TestRun", on_delete=models.CASCADE, related_name="lab_record")

    scenario_id = models.CharField(max_length=120, db_index=True)
    variant = models.CharField(max_length=80, db_index=True)
    application_version = models.CharField(max_length=40, default="1.0.0")
    environment = models.CharField(max_length=80, default="lab-local")
    workload_profile = models.CharField(max_length=64, default="steady")
    seed = models.IntegerField(default=42)

    sequence_group_id = models.CharField(max_length=128, db_index=True)
    attempt_number = models.PositiveIntegerField(default=1)
    state_reset_between_attempts = models.BooleanField(default=False)

    execution_outcome = models.CharField(max_length=32, db_index=True)
    assertion_passed = models.BooleanField(null=True, blank=True)
    next_attempt_failure_label = models.IntegerField(null=True, blank=True)
    label_censored = models.BooleanField(default=False)
    anomaly_label = models.CharField(max_length=24, default="unknown")
    failure_class = models.CharField(max_length=32, default="unknown")
    recovery_label = models.CharField(max_length=32, default="not_observed")

    ground_truth_metadata = models.JSONField(default=dict)
    feature_snapshot = models.JSONField(default=dict)
    prediction_timestamp = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [
            models.Index(fields=["project", "sequence_group_id", "attempt_number"]),
            models.Index(fields=["project", "variant", "scenario_id"]),
        ]


class LabDatasetVersion(models.Model):
    """Immutable, reproducible versioned dataset manifest and partitioned records."""

    dataset_uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="lab_datasets")
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="lab_datasets")
    version = models.PositiveIntegerField()
    name = models.CharField(max_length=150)
    scenario_library_version = models.CharField(max_length=32, default="1.0.0")
    feature_schema_version = models.CharField(max_length=32, default="1.0.0")
    label_schema_version = models.CharField(max_length=32, default=LABEL_SCHEMA_VERSION)

    environment = models.CharField(max_length=80, default="lab-local")
    seed = models.IntegerField(default=42)
    source_campaign_ids = models.JSONField(default=list)
    source_execution_ids = models.JSONField(default=list)
    inclusion_criteria = models.JSONField(default=dict)
    exclusion_criteria = models.JSONField(default=dict)

    partitions = models.JSONField(default=dict)
    records = models.JSONField(default=list)
    record_count = models.PositiveIntegerField(default=0)
    quality_report = models.JSONField(default=dict)
    leakage_check_passed = models.BooleanField(default=False)
    leakage_violations = models.JSONField(default=list)
    checksum_sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-version", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["project", "name", "version"], name="unique_project_dataset_version"),
        ]

"""Persistent database models for testing campaigns, leases, runners, fault cleanup, and reports."""

import uuid

from django.db import models

from apps.accounts.models import User


class TestingCampaign(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        QUEUED = "QUEUED", "Queued"
        RUNNING = "RUNNING", "Running"
        PAUSING = "PAUSING", "Pausing"
        PAUSED = "PAUSED", "Paused"
        CANCELLING = "CANCELLING", "Cancelling"
        CLEANING_UP = "CLEANING_UP", "Cleaning Up"
        COMPLETED = "COMPLETED", "Completed"
        FAILED = "FAILED", "Failed"
        CANCELLED = "CANCELLED", "Cancelled"
        TIMED_OUT = "TIMED_OUT", "Timed Out"
        SAFETY_ABORTED = "SAFETY_ABORTED", "Safety Aborted"

    class Strategy(models.TextChoices):
        SEQUENTIAL = "sequential", "Sequential"
        CONTROLLED_PARALLEL = "controlled_parallel", "Controlled Parallel"
        FIXED_BUDGET = "fixed_budget", "Fixed-Budget Repetition"
        STOP_ON_FAILURE = "stop_on_failure", "Stop On Failure"
        FULL_SUITE = "full_suite", "Full Suite"

    class CleanupStatus(models.TextChoices):
        NOT_NEEDED = "not_needed", "Not Needed"
        PENDING = "pending", "Pending"
        VERIFIED = "verified", "Verified"
        INCOMPLETE = "incomplete", "Incomplete"
        FAILED = "failed", "Failed"
        INTERVENTION_REQUIRED = "intervention_required", "Intervention Required"

    campaign_uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="campaigns")
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="created_campaigns")
    name = models.CharField(max_length=150)
    objective = models.TextField(blank=True, default="")
    environment = models.CharField(max_length=120, default="development")
    commit_sha = models.CharField(max_length=64, blank=True, default="")
    strategy = models.CharField(max_length=40, choices=Strategy.choices, default=Strategy.SEQUENTIAL)
    execution_mode = models.CharField(max_length=40, default="deterministic_fixed_budget")
    adaptive_policy = models.ForeignKey(
        "ml_models.AdaptivePolicy",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="campaigns",
    )
    pinned_model = models.ForeignKey(
        "ml_models.RegisteredModel",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pinned_campaigns",
    )
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.DRAFT, db_index=True)

    max_total_attempts = models.PositiveIntegerField(default=10)
    max_attempts_per_test = models.PositiveIntegerField(default=3)
    max_duration_seconds = models.PositiveIntegerField(default=600)
    execution_timeout_seconds = models.PositiveIntegerField(default=300)
    max_concurrency = models.PositiveIntegerField(default=1)
    max_infra_retries = models.PositiveIntegerField(default=2)

    stop_on_failure = models.BooleanField(default=True)
    full_suite_mandatory = models.BooleanField(default=False)
    production_authorized = models.BooleanField(default=False)

    approved_fault_config = models.JSONField(default=dict, blank=True)
    safety_policy = models.JSONField(default=dict, blank=True)
    pinned_snapshot = models.JSONField(default=dict, blank=True)

    attempts_reserved = models.PositiveIntegerField(default=0)
    attempts_completed = models.PositiveIntegerField(default=0)
    infra_retries_count = models.PositiveIntegerField(default=0)
    passed_attempts = models.PositiveIntegerField(default=0)
    failed_attempts = models.PositiveIntegerField(default=0)
    error_attempts = models.PositiveIntegerField(default=0)

    final_outcome = models.CharField(max_length=64, blank=True, default="")
    stop_reason = models.TextField(blank=True, default="")
    cleanup_status = models.CharField(
        max_length=32,
        choices=CleanupStatus.choices,
        default=CleanupStatus.NOT_NEEDED,
    )
    emergency_stopped = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    started_at = models.DateTimeField(null=True, blank=True)
    paused_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    deadline_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["project", "status", "created_at"]),
        ]

    @property
    def is_terminal(self):
        return self.status in (
            self.Status.COMPLETED,
            self.Status.FAILED,
            self.Status.CANCELLED,
            self.Status.TIMED_OUT,
            self.Status.SAFETY_ABORTED,
        )

    @property
    def remaining_budget(self):
        return max(0, self.max_total_attempts - self.attempts_reserved)

    def __str__(self):
        return f"Campaign #{self.pk} ({self.name} · {self.status})"


class CampaignTestItem(models.Model):
    class ItemStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        RUNNING = "running", "Running"
        PASSED = "passed", "Passed"
        FAILED = "failed", "Failed"
        ERROR = "error", "Error"
        SKIPPED = "skipped", "Skipped"
        CANCELLED = "cancelled", "Cancelled"

    campaign = models.ForeignKey(TestingCampaign, on_delete=models.CASCADE, related_name="items")
    approval = models.ForeignKey(
        "projects.ApprovedRegressionTest",
        on_delete=models.PROTECT,
        related_name="campaign_items",
    )
    order_index = models.PositiveIntegerField(default=0)
    mandatory = models.BooleanField(default=True)
    pinned_revision = models.PositiveIntegerField()
    pinned_digest = models.CharField(max_length=64)
    target_component = models.CharField(max_length=120, blank=True, default="")
    fault_config = models.JSONField(default=dict, blank=True)
    max_attempts = models.PositiveIntegerField(default=1)
    attempts_reserved = models.PositiveIntegerField(default=0)
    attempts_completed = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=24, choices=ItemStatus.choices, default=ItemStatus.PENDING)
    last_decision = models.CharField(max_length=64, blank=True, default="")
    last_decision_reason = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["order_index", "id"]
        constraints = [
            models.UniqueConstraint(fields=["campaign", "approval"], name="unique_campaign_approval"),
            models.UniqueConstraint(fields=["campaign", "order_index"], name="unique_campaign_order"),
        ]

    @property
    def test_id(self):
        return f"test_noir_draft_{self.approval.draft_id}_r{self.pinned_revision}"

    def __str__(self):
        return f"CampaignItem #{self.pk} ({self.test_id} · {self.status})"


class CampaignRunner(models.Model):
    class Status(models.TextChoices):
        ONLINE = "online", "Online"
        STALE = "stale", "Stale"
        DISCONNECTED = "disconnected", "Disconnected"
        STOPPED = "stopped", "Stopped"

    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="campaign_runners")
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="campaign_runners")
    runner_uid = models.CharField(max_length=128)
    name = models.CharField(max_length=120)
    environment = models.CharField(max_length=120, default="development")
    capabilities = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.ONLINE)
    last_heartbeat_at = models.DateTimeField(auto_now=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-last_heartbeat_at"]
        constraints = [
            models.UniqueConstraint(fields=["project", "runner_uid"], name="unique_project_runner_uid"),
        ]

    def __str__(self):
        return f"Runner {self.runner_uid} ({self.status})"


class ExecutionAttempt(models.Model):
    class Status(models.TextChoices):
        LEASED = "LEASED", "Leased"
        ACKNOWLEDGED = "ACKNOWLEDGED", "Acknowledged"
        RUNNING = "RUNNING", "Running"
        COMPLETED = "COMPLETED", "Completed"
        LEASE_EXPIRED = "LEASE_EXPIRED", "Lease Expired"
        CANCELLED = "CANCELLED", "Cancelled"
        FAILED_INFRA = "FAILED_INFRA", "Infrastructure Failure"
        TIMED_OUT = "TIMED_OUT", "Timed Out"

    attempt_uid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    campaign = models.ForeignKey(TestingCampaign, on_delete=models.CASCADE, related_name="attempts")
    item = models.ForeignKey(CampaignTestItem, on_delete=models.CASCADE, related_name="attempts")
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="campaign_attempts")
    runner = models.ForeignKey(CampaignRunner, on_delete=models.SET_NULL, null=True, blank=True, related_name="attempts")
    runner_identifier = models.CharField(max_length=128, blank=True, default="")
    test_run = models.OneToOneField(
        "projects.TestRun",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="campaign_attempt",
    )
    decision_record = models.OneToOneField(
        "intelligence.ExecutionDecision",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="campaign_attempt",
    )

    test_id = models.CharField(max_length=255)
    test_revision = models.PositiveIntegerField()
    attempt_number = models.PositiveIntegerField()
    infra_retry_number = models.PositiveIntegerField(default=0)
    lease_token = models.UUIDField(default=uuid.uuid4)
    lease_expires_at = models.DateTimeField(db_index=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True)

    commit_sha = models.CharField(max_length=64, blank=True, default="")
    environment = models.CharField(max_length=120)
    fault_config = models.JSONField(default=dict, blank=True)
    strategy = models.CharField(max_length=40)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.LEASED, db_index=True)

    assertion_outcome = models.CharField(max_length=32, blank=True, default="")
    runner_error = models.TextField(blank=True, default="")
    available_measurements = models.JSONField(default=dict, blank=True)
    decision = models.CharField(max_length=64, blank=True, default="")
    decision_reason = models.TextField(blank=True, default="")
    safety_status = models.CharField(max_length=32, default="safe")
    cleanup_status = models.CharField(max_length=32, default="not_needed")
    schema_version = models.CharField(max_length=32, default="1.0.0")

    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    duration_ms = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [
            models.Index(fields=["campaign", "status"]),
            models.Index(fields=["campaign", "item", "attempt_number"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["campaign", "item", "attempt_number", "infra_retry_number"],
                name="unique_campaign_attempt_retry",
            ),
        ]

    def __str__(self):
        return f"Attempt #{self.attempt_number}.{self.infra_retry_number} ({self.test_id} · {self.status})"


class ActiveFaultLease(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        CLEANUP_REQUESTED = "CLEANUP_REQUESTED", "Cleanup Requested"
        CLEANED = "CLEANED", "Cleaned"
        EXPIRED = "EXPIRED", "Expired"
        CLEANUP_FAILED = "CLEANUP_FAILED", "Cleanup Failed"
        INTERVENTION_REQUIRED = "INTERVENTION_REQUIRED", "Intervention Required"

    campaign = models.ForeignKey(TestingCampaign, on_delete=models.CASCADE, related_name="fault_leases")
    attempt = models.ForeignKey(ExecutionAttempt, on_delete=models.SET_NULL, null=True, blank=True, related_name="fault_leases")
    fault_injection = models.ForeignKey(
        "projects.FaultInjection",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="campaign_leases",
    )
    project = models.ForeignKey("projects.Project", on_delete=models.CASCADE, related_name="active_fault_leases")
    fault_type = models.CharField(max_length=50)
    target = models.CharField(max_length=120)
    parameters = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.ACTIVE, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    cleaned_at = models.DateTimeField(null=True, blank=True)
    verified_by_runner = models.CharField(max_length=128, blank=True, default="")
    verification_details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["project", "target", "status"]),
        ]

    def __str__(self):
        return f"FaultLease #{self.pk} ({self.fault_type} -> {self.target} · {self.status})"


class CampaignEvent(models.Model):
    campaign = models.ForeignKey(TestingCampaign, on_delete=models.CASCADE, related_name="events")
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    event_type = models.CharField(max_length=64, db_index=True)
    from_status = models.CharField(max_length=32, blank=True, default="")
    to_status = models.CharField(max_length=32, blank=True, default="")
    reason = models.TextField(blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"CampaignEvent #{self.pk} ({self.event_type} · campaign #{self.campaign_id})"


class CampaignReport(models.Model):
    campaign = models.OneToOneField(TestingCampaign, on_delete=models.CASCADE, related_name="report")
    schema_version = models.CharField(max_length=32, default="1.0.0")
    report_data = models.JSONField(default=dict)
    generated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"CampaignReport for Campaign #{self.campaign_id}"

"""DRF serializers and request validators for automated testing campaigns."""

import hashlib

from rest_framework import serializers

from apps.projects.models import ApprovedRegressionTest

from .models import (
    ActiveFaultLease,
    CampaignEvent,
    CampaignRunner,
    CampaignTestItem,
    ExecutionAttempt,
    TestingCampaign,
)


class CampaignItemInputSerializer(serializers.Serializer):
    approval_id = serializers.IntegerField(min_value=1)
    mandatory = serializers.BooleanField(default=True)
    max_attempts = serializers.IntegerField(min_value=1, max_value=20, required=False)
    target_component = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    fault_config = serializers.JSONField(required=False, default=dict)


class CampaignCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    objective = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")
    environment = serializers.CharField(max_length=120, default="development")
    commit_sha = serializers.RegexField(
        r"^(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})$",
        required=False,
        allow_blank=True,
        default="",
    )
    strategy = serializers.ChoiceField(
        choices=TestingCampaign.Strategy.choices,
        default=TestingCampaign.Strategy.SEQUENTIAL,
    )
    max_total_attempts = serializers.IntegerField(min_value=1, max_value=100, default=10)
    max_attempts_per_test = serializers.IntegerField(min_value=1, max_value=20, default=3)
    max_duration_seconds = serializers.IntegerField(min_value=10, max_value=7200, default=600)
    execution_timeout_seconds = serializers.IntegerField(min_value=5, max_value=900, default=300)
    max_concurrency = serializers.IntegerField(min_value=1, max_value=8, default=1)
    max_infra_retries = serializers.IntegerField(min_value=0, max_value=10, default=2)
    stop_on_failure = serializers.BooleanField(default=True)
    full_suite_mandatory = serializers.BooleanField(default=False)
    production_authorized = serializers.BooleanField(default=False)
    approved_fault_config = serializers.JSONField(required=False, default=dict)
    safety_policy = serializers.JSONField(required=False, default=dict)
    items = CampaignItemInputSerializer(many=True, allow_empty=False, max_length=50)

    def validate(self, attrs):
        project = self.context["project"]
        seen_ids = set()
        resolved_items = []
        for idx, item in enumerate(attrs["items"]):
            aid = item["approval_id"]
            if aid in seen_ids:
                raise serializers.ValidationError({"items": f"Duplicate approved test ID {aid}."})
            seen_ids.add(aid)

            approval = (
                ApprovedRegressionTest.objects.select_related("draft__fault", "draft__requirement")
                .filter(pk=aid)
                .first()
            )
            if approval is None:
                raise serializers.ValidationError({"items": f"Approved test #{aid} does not exist."})

            draft = approval.draft
            owner_project_id = draft.fault.project_id if draft.fault_id else draft.requirement.project_id
            if owner_project_id != project.pk:
                raise serializers.ValidationError({"items": f"Approved test #{aid} does not belong to this project."})

            expected_digest = hashlib.sha256((approval.source or "").encode()).hexdigest()
            if not approval.source or approval.digest != expected_digest:
                raise serializers.ValidationError({"items": f"Approved test #{aid} failed integrity verification."})

            resolved_items.append((idx, approval, item))

        attrs["resolved_items"] = resolved_items
        return attrs


class CampaignTestItemSerializer(serializers.ModelSerializer):
    test_id = serializers.ReadOnlyField()

    class Meta:
        model = CampaignTestItem
        fields = [
            "id",
            "approval_id",
            "test_id",
            "order_index",
            "mandatory",
            "pinned_revision",
            "pinned_digest",
            "target_component",
            "fault_config",
            "max_attempts",
            "attempts_reserved",
            "attempts_completed",
            "status",
            "last_decision",
            "last_decision_reason",
        ]


class ActiveFaultLeaseSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActiveFaultLease
        fields = [
            "id",
            "attempt_id",
            "fault_type",
            "target",
            "parameters",
            "status",
            "expires_at",
            "cleaned_at",
            "verified_by_runner",
            "verification_details",
            "created_at",
        ]


class TestingCampaignSerializer(serializers.ModelSerializer):
    items = CampaignTestItemSerializer(many=True, read_only=True)
    fault_leases = ActiveFaultLeaseSerializer(many=True, read_only=True)
    remaining_budget = serializers.ReadOnlyField()
    is_terminal = serializers.ReadOnlyField()
    created_by_username = serializers.ReadOnlyField(source="created_by.username")

    class Meta:
        model = TestingCampaign
        fields = [
            "id",
            "campaign_uid",
            "project_id",
            "created_by_username",
            "name",
            "objective",
            "environment",
            "commit_sha",
            "strategy",
            "execution_mode",
            "status",
            "is_terminal",
            "max_total_attempts",
            "max_attempts_per_test",
            "max_duration_seconds",
            "execution_timeout_seconds",
            "max_concurrency",
            "max_infra_retries",
            "stop_on_failure",
            "full_suite_mandatory",
            "production_authorized",
            "approved_fault_config",
            "safety_policy",
            "pinned_snapshot",
            "attempts_reserved",
            "attempts_completed",
            "remaining_budget",
            "infra_retries_count",
            "passed_attempts",
            "failed_attempts",
            "error_attempts",
            "final_outcome",
            "stop_reason",
            "cleanup_status",
            "emergency_stopped",
            "created_at",
            "updated_at",
            "started_at",
            "paused_at",
            "completed_at",
            "deadline_at",
            "items",
            "fault_leases",
        ]


class ExecutionAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExecutionAttempt
        fields = [
            "id",
            "attempt_uid",
            "campaign_id",
            "item_id",
            "runner_identifier",
            "test_run_id",
            "decision_record_id",
            "test_id",
            "test_revision",
            "attempt_number",
            "infra_retry_number",
            "lease_expires_at",
            "acknowledged_at",
            "commit_sha",
            "environment",
            "fault_config",
            "strategy",
            "status",
            "assertion_outcome",
            "runner_error",
            "available_measurements",
            "decision",
            "decision_reason",
            "safety_status",
            "cleanup_status",
            "schema_version",
            "started_at",
            "completed_at",
            "duration_ms",
            "created_at",
        ]


class CampaignEventSerializer(serializers.ModelSerializer):
    actor_username = serializers.ReadOnlyField(source="actor.username", default=None)

    class Meta:
        model = CampaignEvent
        fields = [
            "id",
            "event_type",
            "from_status",
            "to_status",
            "reason",
            "metadata",
            "actor_username",
            "created_at",
        ]


class CampaignRunnerSerializer(serializers.ModelSerializer):
    class Meta:
        model = CampaignRunner
        fields = [
            "id",
            "runner_uid",
            "name",
            "environment",
            "capabilities",
            "status",
            "last_heartbeat_at",
            "created_at",
        ]


class RunnerHeartbeatSerializer(serializers.Serializer):
    runner_uid = serializers.CharField(max_length=128)
    name = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    environment = serializers.CharField(max_length=120, required=False, default="development")
    capabilities = serializers.JSONField(required=False, default=dict)


class AttemptResultSubmissionSerializer(serializers.Serializer):
    lease_token = serializers.UUIDField()
    digest = serializers.RegexField(r"^[0-9a-f]{64}$")
    commit = serializers.RegexField(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
    dirty = serializers.BooleanField()
    request_id = serializers.UUIDField()
    status = serializers.ChoiceField(choices=("passed", "failed", "error", "skipped", "cancelled"))
    output = serializers.CharField(max_length=3000, allow_blank=True)
    duration_ms = serializers.IntegerField(min_value=0, max_value=2147483647)
    runner_error = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")
    available_measurements = serializers.JSONField(required=False, default=dict)
    cleanup = serializers.JSONField(required=False, default=dict)


class CleanupVerificationSerializer(serializers.Serializer):
    fault_lease_id = serializers.IntegerField(min_value=1)
    verified = serializers.BooleanField()
    runner_uid = serializers.CharField(max_length=128, required=False, allow_blank=True, default="")
    details = serializers.JSONField(required=False, default=dict)

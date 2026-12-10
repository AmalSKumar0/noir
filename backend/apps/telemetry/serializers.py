"""DRF serializers for telemetry APIs."""

from rest_framework import serializers

from .models import (
    BaselineComparison,
    ExecutionTelemetrySummary,
    ObservationWindowRecord,
    StructuredLogEvent,
    TelemetryBaseline,
    TelemetryDatasetExport,
    TelemetryObservation,
)


class TelemetryObservationSerializer(serializers.ModelSerializer):
    class Meta:
        model = TelemetryObservation
        fields = [
            "id",
            "observation_uid",
            "run_id",
            "campaign_id",
            "attempt_id",
            "fault_injection_id",
            "metric_name",
            "numeric_value",
            "structured_value",
            "unit",
            "event_timestamp",
            "ingested_at",
            "source",
            "target_component",
            "window",
            "collection_method",
            "attributes",
            "quality_status",
            "quality_notes",
            "schema_version",
        ]


class ObservationWindowSerializer(serializers.ModelSerializer):
    class Meta:
        model = ObservationWindowRecord
        fields = [
            "id",
            "run_id",
            "campaign_id",
            "attempt_id",
            "fault_injection_id",
            "window_name",
            "started_at",
            "ended_at",
            "sample_count",
            "completeness",
            "metrics_summary",
            "data_quality",
            "created_at",
        ]


class ExecutionTelemetrySummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = ExecutionTelemetrySummary
        fields = [
            "id",
            "project_id",
            "run_id",
            "campaign_id",
            "attempt_id",
            "fault_injection_id",
            "test_id",
            "test_revision",
            "attempt_number",
            "runner_id",
            "commit_sha",
            "environment",
            "started_at",
            "ended_at",
            "duration_ms",
            "assertion_outcome",
            "expected_behavior",
            "observed_behavior",
            "failure_classification",
            "runner_error",
            "fixture_error",
            "timeout_occurred",
            "retry_count",
            "cancellation_status",
            "cleanup_status",
            "http_metrics",
            "system_metrics",
            "db_metrics",
            "dependency_metrics",
            "worker_metrics",
            "fault_telemetry",
            "unavailable_sources",
            "quality_summary",
            "schema_version",
            "created_at",
        ]


class TelemetryBaselineSerializer(serializers.ModelSerializer):
    class Meta:
        model = TelemetryBaseline
        fields = [
            "id",
            "project_id",
            "version",
            "name",
            "environment",
            "commit_sha",
            "target_component",
            "workload_label",
            "fault_type",
            "sample_count",
            "stats",
            "source_run_ids",
            "data_quality",
            "created_at",
        ]


class BaselineComparisonSerializer(serializers.ModelSerializer):
    baseline_name = serializers.ReadOnlyField(source="baseline.name")
    baseline_version = serializers.ReadOnlyField(source="baseline.version")

    class Meta:
        model = BaselineComparison
        fields = [
            "id",
            "summary_id",
            "baseline_id",
            "baseline_name",
            "baseline_version",
            "compatible_context",
            "incompatibility_reasons",
            "deltas",
            "computed_at",
        ]


class StructuredLogEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = StructuredLogEvent
        fields = [
            "id",
            "run_id",
            "campaign_id",
            "fault_injection_id",
            "timestamp",
            "ingested_at",
            "severity",
            "component",
            "event_type",
            "error_code",
            "exception_type",
            "message",
            "trace_id",
            "span_id",
            "attributes",
            "schema_version",
        ]


class TelemetryDatasetExportSerializer(serializers.ModelSerializer):
    class Meta:
        model = TelemetryDatasetExport
        fields = [
            "id",
            "dataset_uid",
            "project_id",
            "export_format",
            "schema_version",
            "feature_schema_version",
            "time_range_start",
            "time_range_end",
            "inclusion_criteria",
            "exclusion_criteria",
            "source_run_ids",
            "record_count",
            "digest_sha256",
            "created_at",
        ]

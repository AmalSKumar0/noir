"""Authorized REST API views for structured telemetry, baselines, quality, features, and dataset exports."""

from django.db.models import Count
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_datetime
from rest_framework import serializers, status
from rest_framework.response import Response

from apps.campaigns.models import ExecutionAttempt, TestingCampaign
from apps.projects.models import FaultInjection, TestRun
from apps.projects.regression_drafts import ProjectScopedView
from core.pagination import DefaultPagination

from .contracts import DataQualityStatus, collector_registry
from .dataset_export import export_project_dataset
from .features import TemporalFeatureExtractor
from .models import (
    BaselineComparison,
    ExecutionTelemetrySummary,
    ObservationWindowRecord,
    StructuredLogEvent,
    TelemetryBaseline,
    TelemetryDatasetExport,
    TelemetryObservation,
)
from .pipeline import (
    TelemetryIngestionPipeline,
    compare_summary_to_baseline,
    create_baseline_from_summaries,
)
from .serializers import (
    BaselineComparisonSerializer,
    ExecutionTelemetrySummarySerializer,
    ObservationWindowSerializer,
    StructuredLogEventSerializer,
    TelemetryBaselineSerializer,
    TelemetryDatasetExportSerializer,
    TelemetryObservationSerializer,
)


def _resolve_project_refs(project, data):
    run = None
    campaign = None
    attempt = None
    fault_injection = None

    if data.get("run_id"):
        run = get_object_or_404(TestRun, pk=data["run_id"], project=project)
    if data.get("campaign_id"):
        campaign = get_object_or_404(TestingCampaign, pk=data["campaign_id"], project=project)
    if data.get("attempt_uid"):
        attempt = get_object_or_404(ExecutionAttempt, attempt_uid=data["attempt_uid"], project=project)
        if run is None and attempt.test_run_id:
            run = attempt.test_run
        if campaign is None:
            campaign = attempt.campaign
    if data.get("fault_id"):
        fault_injection = get_object_or_404(FaultInjection, pk=data["fault_id"], project=project)
    return run, campaign, attempt, fault_injection


class TelemetryIngestView(ProjectScopedView):
    """Ingests bounded batches of normalized metrics, observation windows, structured logs, or OTel JSON."""

    def post(self, request, **kwargs):
        if not isinstance(request.data, dict):
            return Response({"detail": "Telemetry payload must be a JSON object."}, status=status.HTTP_400_BAD_REQUEST)

        run, campaign, attempt, fault_injection = _resolve_project_refs(self.project, request.data)
        try:
            result = TelemetryIngestionPipeline().ingest_batch(
                project=self.project,
                payload=request.data,
                run=run,
                campaign=campaign,
                attempt=attempt,
                fault_injection=fault_injection,
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)


class RunTelemetryDetailView(ProjectScopedView):
    """Retrieves execution summary, raw observations, windows, logs, comparisons, and quality for one run."""

    def get(self, request, run_id, **kwargs):
        run = get_object_or_404(TestRun, pk=run_id, project=self.project)
        summary = ExecutionTelemetrySummary.objects.filter(project=self.project, run=run).first()
        if summary is None:
            summary = TelemetryIngestionPipeline().rebuild_summary_for_run(project=self.project, run=run)

        observations = TelemetryObservation.objects.filter(project=self.project, run=run)[:200]
        windows = ObservationWindowRecord.objects.filter(project=self.project, run=run)
        logs = StructuredLogEvent.objects.filter(project=self.project, run=run)[:200]
        comparisons = BaselineComparison.objects.filter(project=self.project, summary=summary).select_related("baseline")[:20]

        return Response({
            "summary": ExecutionTelemetrySummarySerializer(summary).data,
            "windows": ObservationWindowSerializer(windows, many=True).data,
            "observations": TelemetryObservationSerializer(observations, many=True).data,
            "logs": StructuredLogEventSerializer(logs, many=True).data,
            "baseline_comparisons": BaselineComparisonSerializer(comparisons, many=True).data,
            "collectors": collector_registry.descriptors(),
        })


class CampaignTelemetryView(ProjectScopedView):
    """Retrieves aggregated telemetry summaries, windows, and quality counts for a campaign."""

    def get(self, request, campaign_id, **kwargs):
        campaign = get_object_or_404(TestingCampaign, pk=campaign_id, project=self.project)
        summaries = list(ExecutionTelemetrySummary.objects.filter(project=self.project, campaign=campaign).order_by("created_at", "id"))
        windows = ObservationWindowRecord.objects.filter(project=self.project, campaign=campaign)[:100]
        obs_counts = dict(
            TelemetryObservation.objects.filter(project=self.project, campaign=campaign)
            .values("quality_status")
            .annotate(total=Count("id"))
            .values_list("quality_status", "total")
        )
        durations = [s.duration_ms for s in summaries if s.duration_ms is not None]
        return Response({
            "campaign_id": campaign.pk,
            "runs_count": len(summaries),
            "avg_duration_ms": round(sum(durations) / len(durations), 2) if durations else None,
            "quality_counts": obs_counts,
            "summaries": ExecutionTelemetrySummarySerializer(summaries[:100], many=True).data,
            "windows": ObservationWindowSerializer(windows, many=True).data,
        })


class ObservationWindowsListView(ProjectScopedView):
    def get(self, request, **kwargs):
        qs = ObservationWindowRecord.objects.filter(project=self.project)
        if request.query_params.get("run_id"):
            qs = qs.filter(run_id=request.query_params["run_id"])
        if request.query_params.get("campaign_id"):
            qs = qs.filter(campaign_id=request.query_params["campaign_id"])
        if request.query_params.get("window_name"):
            qs = qs.filter(window_name=request.query_params["window_name"])
        return Response(ObservationWindowSerializer(qs[:100], many=True).data)


class TelemetryBaselineView(ProjectScopedView):
    def get(self, request, **kwargs):
        baselines = TelemetryBaseline.objects.filter(project=self.project)[:50]
        comparisons = BaselineComparison.objects.filter(project=self.project).select_related("baseline")[:50]
        return Response({
            "baselines": TelemetryBaselineSerializer(baselines, many=True).data,
            "comparisons": BaselineComparisonSerializer(comparisons, many=True).data,
        })

    def post(self, request, **kwargs):
        action = request.data.get("action") or "create"
        if action == "compare":
            summary_id = serializers.IntegerField(min_value=1).run_validation(request.data.get("summary_id"))
            baseline_id = serializers.IntegerField(min_value=1).run_validation(request.data.get("baseline_id"))
            summary = get_object_or_404(ExecutionTelemetrySummary, pk=summary_id, project=self.project)
            baseline = get_object_or_404(TelemetryBaseline, pk=baseline_id, project=self.project)
            cmp_row = compare_summary_to_baseline(summary, baseline)
            return Response(BaselineComparisonSerializer(cmp_row).data, status=status.HTTP_201_CREATED)

        name = serializers.CharField(max_length=150).run_validation(request.data.get("name"))
        environment = serializers.CharField(max_length=120).run_validation(request.data.get("environment"))
        run_ids = request.data.get("run_ids") or []
        if run_ids:
            summaries = list(ExecutionTelemetrySummary.objects.filter(project=self.project, run_id__in=run_ids))
        else:
            summaries = list(
                ExecutionTelemetrySummary.objects.filter(project=self.project, environment=environment, assertion_outcome="passed")[:20]
            )
        if not summaries:
            return Response({"detail": "No eligible telemetry summaries found to construct a baseline."}, status=status.HTTP_400_BAD_REQUEST)

        baseline = create_baseline_from_summaries(
            project=self.project,
            name=name,
            environment=environment,
            summaries=summaries,
            target_component=str(request.data.get("target_component") or ""),
            workload_label=str(request.data.get("workload_label") or ""),
        )
        return Response(TelemetryBaselineSerializer(baseline).data, status=status.HTTP_201_CREATED)


class StructuredLogsListView(ProjectScopedView):
    def get(self, request, **kwargs):
        qs = StructuredLogEvent.objects.filter(project=self.project)
        if request.query_params.get("run_id"):
            qs = qs.filter(run_id=request.query_params["run_id"])
        if request.query_params.get("campaign_id"):
            qs = qs.filter(campaign_id=request.query_params["campaign_id"])
        if request.query_params.get("severity"):
            qs = qs.filter(severity=request.query_params["severity"].upper())
        if request.query_params.get("trace_id"):
            qs = qs.filter(trace_id=request.query_params["trace_id"])
        if "page" in request.query_params:
            paginator = DefaultPagination()
            page = paginator.paginate_queryset(qs, request, view=self)
            return paginator.get_paginated_response(StructuredLogEventSerializer(page, many=True).data)
        return Response(StructuredLogEventSerializer(qs[:200], many=True).data)


class TelemetryQualityView(ProjectScopedView):
    def get(self, request, **kwargs):
        obs_qs = TelemetryObservation.objects.filter(project=self.project)
        if request.query_params.get("run_id"):
            obs_qs = obs_qs.filter(run_id=request.query_params["run_id"])
        counts = {
            key: obs_qs.filter(quality_status=key).count()
            for key in DataQualityStatus.ALL
        }
        incomplete_windows = ObservationWindowRecord.objects.filter(
            project=self.project, completeness__in=["partial", "unavailable", "incomplete"]
        ).count()
        recent_summaries = list(ExecutionTelemetrySummary.objects.filter(project=self.project)[:20])
        return Response({
            "project_id": self.project.pk,
            "observation_quality_counts": counts,
            "total_observations": sum(counts.values()),
            "incomplete_windows_count": incomplete_windows,
            "recent_summaries_count": len(recent_summaries),
            "collectors": collector_registry.descriptors(),
            "summaries": ExecutionTelemetrySummarySerializer(recent_summaries, many=True).data,
        })


class RunFeaturesView(ProjectScopedView):
    def get(self, request, run_id, **kwargs):
        run = get_object_or_404(TestRun, pk=run_id, project=self.project)
        summary = ExecutionTelemetrySummary.objects.filter(project=self.project, run=run).first()
        pred_ts = summary.created_at if summary else run.created_at
        extracted = TemporalFeatureExtractor().extract(
            project=self.project,
            prediction_timestamp=pred_ts,
            test_id=run.suite_name,
            environment=run.environment,
            fault_config=summary.fault_telemetry if summary else None,
        )
        return Response(extracted)


class TelemetryDatasetExportView(ProjectScopedView):
    def get(self, request, **kwargs):
        exports = TelemetryDatasetExport.objects.filter(project=self.project)[:50]
        return Response(TelemetryDatasetExportSerializer(exports, many=True).data)

    def post(self, request, **kwargs):
        fmt = str(request.data.get("export_format") or "jsonl").lower()
        environment = request.data.get("environment")
        exclude_infra = bool(request.data.get("exclude_infrastructure_errors", False))
        start_ts = parse_datetime(request.data["start_ts"]) if request.data.get("start_ts") else None
        end_ts = parse_datetime(request.data["end_ts"]) if request.data.get("end_ts") else None
        try:
            exported = export_project_dataset(
                project=self.project,
                user=request.user,
                export_format=fmt,
                start_ts=start_ts,
                end_ts=end_ts,
                environment=environment,
                exclude_infrastructure_errors=exclude_infra,
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        if request.query_params.get("download") == "1":
            ctype = "text/csv" if fmt == "csv" else "application/x-ndjson"
            resp = HttpResponse(exported["content"], content_type=ctype)
            resp["Content-Disposition"] = f'attachment; filename="noir-telemetry-{exported["manifest"]["dataset_uid"]}.{fmt}"'
            return resp
        return Response(exported, status=status.HTTP_201_CREATED)

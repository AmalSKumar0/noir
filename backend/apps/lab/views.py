"""REST API views for Noir Lab scenarios, real dataset-generation campaigns, and dataset registry."""

import json
import time

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.response import Response

from apps.projects.models import TestRun
from apps.projects.regression_drafts import ProjectScopedView

from .dataset_builder import LabDatasetBuilder, validate_records_no_leakage
from .models import LabDatasetVersion, LabExperimentRun
from .runner import EXECUTION_PROFILES, LabExperimentRunner, load_lab_modules


class LabScenariosView(ProjectScopedView):
    def get(self, request, **kwargs):
        VARIANT_DEFINITIONS, _, SCENARIOS, _ = load_lab_modules()
        return Response({
            "variants": [
                {"id": k, **v} for k, v in VARIANT_DEFINITIONS.items()
            ],
            "scenarios": list(SCENARIOS.values()),
            "profiles": EXECUTION_PROFILES,
        })


class LabBreakpointView(ProjectScopedView):
    throttle_scope = "lab_breakpoint"

    def post(self, request, **kwargs):
        variants, *_ = load_lab_modules()
        from breakpoint_campaign import run_campaign

        class Options(serializers.Serializer):
            variant = serializers.ChoiceField(choices=variants, default="healthy_v1")
            limit_ms = serializers.IntegerField(min_value=1, max_value=500, default=60)
            workers = serializers.IntegerField(min_value=0, max_value=4, default=1)
            max_delay_ms = serializers.IntegerField(min_value=10, max_value=400, default=240)
            seed = serializers.IntegerField(default=42)

        options = Options(data=request.data)
        options.is_valid(raise_exception=True)
        started = time.monotonic()
        try:
            report = run_campaign(**options.validated_data)
        except ValueError as exc:
            raise serializers.ValidationError({"detail": str(exc)}) from exc
        outcome = report["outcome"]
        run_status = TestRun.Status.FAILED
        if outcome == "no_failure_observed":
            run_status = TestRun.Status.PASSED
        elif outcome == "inconclusive":
            run_status = TestRun.Status.ERROR
        run = TestRun.objects.create(
            project=self.project, executor=request.user, environment="lab-local",
            suite_name="Noir Lab breakpoint campaign", command="noir lab breakpoint",
            status=run_status, total_tests=1, passed_tests=int(run_status == TestRun.Status.PASSED),
            failed_tests=int(run_status == TestRun.Status.FAILED),
            duration_ms=round((time.monotonic() - started) * 1000), logs=json.dumps(report),
        )
        return Response({"run_id": run.pk, **report}, status=status.HTTP_201_CREATED)


class LabCampaignRunView(ProjectScopedView):
    throttle_scope = "lab_matrix"

    def get(self, request, **kwargs):
        runs = LabExperimentRun.objects.filter(project=self.project).order_by("-created_at", "-id")[:100]
        return Response([
            {
                "id": r.pk,
                "test_run_id": r.test_run_id,
                "scenario_id": r.scenario_id,
                "variant": r.variant,
                "environment": r.environment,
                "workload_profile": r.workload_profile,
                "sequence_group_id": r.sequence_group_id,
                "attempt_number": r.attempt_number,
                "execution_outcome": r.execution_outcome,
                "next_attempt_failure_label": r.next_attempt_failure_label,
                "label_censored": r.label_censored,
                "failure_class": r.failure_class,
                "anomaly_label": r.anomaly_label,
                "recovery_label": r.recovery_label,
                "created_at": r.created_at.isoformat(),
            }
            for r in runs
        ])

    def post(self, request, **kwargs):
        profile = str(request.data.get("profile") or "smoke")
        list_of_names = serializers.ListField(child=serializers.CharField(max_length=120), max_length=64, allow_null=True)
        variants = list_of_names.run_validation(request.data.get("variants"))
        scenarios = list_of_names.run_validation(request.data.get("scenarios"))
        attempts = request.data.get("attempts_per_sequence")
        req_count = request.data.get("requests_per_attempt")
        workload_profile = request.data.get("workload_profile")
        state_reset = serializers.BooleanField().run_validation(request.data.get("state_reset_between_attempts", False))
        seed = serializers.IntegerField().run_validation(request.data.get("seed", 42))
        environment = str(request.data.get("environment") or "lab-local")

        try:
            result = LabExperimentRunner().execute_matrix(
                project=self.project,
                user=request.user,
                profile_name=profile,
                variants=variants,
                scenarios=scenarios,
                attempts_per_sequence=attempts,
                requests_per_attempt=req_count,
                workload_profile=workload_profile,
                state_reset_between_attempts=state_reset,
                seed=seed,
                environment=environment,
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(result, status=status.HTTP_201_CREATED)


def _serialize_dataset(ds: LabDatasetVersion, include_records: bool = False):
    data = {
        "id": ds.pk,
        "dataset_uid": str(ds.dataset_uid),
        "project_id": ds.project_id,
        "name": ds.name,
        "version": ds.version,
        "scenario_library_version": ds.scenario_library_version,
        "feature_schema_version": ds.feature_schema_version,
        "label_schema_version": ds.label_schema_version,
        "environment": ds.environment,
        "seed": ds.seed,
        "source_campaign_ids": ds.source_campaign_ids,
        "source_execution_ids": ds.source_execution_ids,
        "partitions": {k: len(v) for k, v in (ds.partitions or {}).items()},
        "record_count": ds.record_count,
        "quality_report": ds.quality_report,
        "leakage_check_passed": ds.leakage_check_passed,
        "leakage_violations": ds.leakage_violations,
        "checksum_sha256": ds.checksum_sha256,
        "created_at": ds.created_at.isoformat(),
    }
    if include_records:
        data["records"] = ds.records
    return data


class LabDatasetsView(ProjectScopedView):
    def get(self, request, **kwargs):
        datasets = LabDatasetVersion.objects.filter(project=self.project)[:50]
        return Response([_serialize_dataset(d) for d in datasets])

    def post(self, request, **kwargs):
        name = serializers.CharField(max_length=150).run_validation(request.data.get("name") or "noir-lab-dataset")
        environment = str(request.data.get("environment") or "lab-local")
        seed = serializers.IntegerField().run_validation(request.data.get("seed", 42))
        unseen_variant = request.data.get("unseen_variant")
        try:
            ds = LabDatasetBuilder().build_dataset(
                project=self.project,
                user=request.user,
                name=name,
                environment=environment,
                seed=seed,
                unseen_variant=unseen_variant,
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(_serialize_dataset(ds), status=status.HTTP_201_CREATED)


class LabDatasetValidateView(ProjectScopedView):
    def post(self, request, dataset_id, **kwargs):
        ds = get_object_or_404(LabDatasetVersion, pk=dataset_id, project=self.project)
        violations = validate_records_no_leakage(ds.records or [], ds.partitions or {})
        return Response({
            "dataset_id": ds.pk,
            "version": ds.version,
            "leakage_check_passed": len(violations) == 0,
            "violations": violations,
            "quality_report": ds.quality_report,
        })


class LabDatasetExportView(ProjectScopedView):
    def get(self, request, dataset_id, **kwargs):
        ds = get_object_or_404(LabDatasetVersion, pk=dataset_id, project=self.project)
        fmt = str(
            request.query_params.get("export_format")
            or request.query_params.get("fmt")
            or "jsonl"
        ).lower()
        try:
            content = LabDatasetBuilder().export_dataset(ds, fmt=fmt)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if request.query_params.get("download") == "1":
            ctype = "text/csv" if fmt == "csv" else "application/x-ndjson"
            resp = HttpResponse(content, content_type=ctype)
            resp["Content-Disposition"] = f'attachment; filename="noir-lab-{ds.name}-v{ds.version}.{fmt}"'
            return resp
        return Response({
            "manifest": _serialize_dataset(ds),
            "format": fmt,
            "content": content,
        })

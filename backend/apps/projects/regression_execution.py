import hashlib
import keyword

from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.response import Response

from apps.intelligence.interfaces import default_registry
from apps.intelligence.policies import MAX_APPROVED_BUDGET

from .models import TestCaseResult, ApprovedRegressionTest, RegressionExecution, RegressionTestDraft, TestRun
from .regression_drafts import DraftSourceView, redact


class Mapping(serializers.Serializer):
    revision = serializers.IntegerField(min_value=1)
    fixture = serializers.RegexField(r"^[a-zA-Z_][a-zA-Z_0-9]*$", max_length=80)
    field = serializers.CharField(max_length=120)
    expected = serializers.JSONField()

    def validate_expected(self, value):
        if type(value) not in (str, bool, int, float) or len(str(value)) > 500:
            raise serializers.ValidationError("Use a JSON string, number or boolean.")
        return value

    def validate_fixture(self, value):
        if keyword.iskeyword(value):
            raise serializers.ValidationError("Use a Python fixture name.")
        return value


def render(draft, mapping):
    name = f"test_noir_draft_{draft.pk}_r{draft.revision}"
    fixture, field, expected = (mapping[key] for key in ("fixture", "field", "expected"))
    return (
        f"def {name}(request):\n"
        f"    observation = request.getfixturevalue({fixture!r})\n"
        f"    actual = observation[{field!r}]\n"
        f"    expected = {expected!r}\n"
        '    assert type(actual) is type(expected) and actual == expected, "Noir expectation mismatch"\n'
    )


class RunResult(serializers.Serializer):
    environment = serializers.CharField(max_length=120, required=False)
    series = serializers.CharField(max_length=160, required=False)
    attempt = serializers.IntegerField(min_value=1, max_value=10000, default=1)

    def validate(self, data):
        if data["attempt"] > 1 and not data.get("series"):
            raise serializers.ValidationError({"series": "Supply the original run series for a retry."})
        return data

    revision = serializers.IntegerField(min_value=1)
    digest = serializers.RegexField(r"^[0-9a-f]{64}$")
    commit = serializers.RegexField(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
    dirty = serializers.BooleanField()
    request_id = serializers.UUIDField()
    status = serializers.ChoiceField(choices=("failed", "passed", "error"))
    output = serializers.CharField(max_length=3000)
    duration_ms = serializers.IntegerField(min_value=0, max_value=2147483647)


def history(draft):
    return [
        {
            "revision": row.approval.revision,
            "commit": row.commit,
            "dirty": row.dirty,
            "insight": row.insight,
            "decision_record": row.decision_record.to_api_payload() if getattr(row, "decision_record", None) else None,
            "attempt": row.run.attempt,
            "status": row.run.status,
            "output": row.run.logs,
            "id": row.run_id,
        }
        for row in RegressionExecution.objects.filter(approval__draft=draft)
        .select_related("approval", "run", "decision_record")
        .order_by("-id")[:50]
    ]


class RegressionPilotView(DraftSourceView):

    def get(self, request, index, **kwargs):
        draft = get_object_or_404(self.source.test_drafts, criterion_index=index)
        revision = serializers.IntegerField(min_value=1).run_validation(request.query_params.get("revision", draft.revision))
        approval = draft.approvals.filter(revision=revision).first()
        return Response({
            "approval": {"source": approval.source, "digest": approval.digest, "revision": approval.revision} if approval else None,
            "history": history(draft),
            "engine_status": {
                **default_registry.engine_status_summary(project_id=self.project.pk),
                "max_approved_budget": MAX_APPROVED_BUDGET,
            },
        })

    @transaction.atomic
    def post(self, request, index, **kwargs):
        draft = get_object_or_404(self.source.test_drafts.select_for_update(), criterion_index=index)
        intent = request.data.get("intent")
        if intent == "record":
            return self.record(request, draft)
        if intent not in ("preview", "approve"):
            raise serializers.ValidationError({"detail": "Choose preview or approve."})
        form = Mapping(data=request.data)
        form.is_valid(raise_exception=True)
        if form.validated_data["revision"] != draft.revision:
            return Response({"detail": "Reopen the saved draft before rendering."}, status=409)
        source = render(draft, form.validated_data)
        digest = hashlib.sha256(source.encode()).hexdigest()
        if intent == "approve":
            if draft.requirement_id and draft.content.get("open_questions"):
                return Response({"detail": "Resolve the open questions in the draft and save before approval."}, status=409)
            if request.data.get("digest") != digest:
                return Response({"detail": "Preview this mapping before approving."}, status=409)
            approval, _ = ApprovedRegressionTest.objects.get_or_create(
                draft=draft, revision=draft.revision, defaults={"source": source, "digest": digest,
                "snapshot": {"content": draft.content, "evidence": draft.evidence, "mapping": form.validated_data}})
            if approval.digest != digest:
                return Response({"detail": "This revision already has an approved test. Save a new draft revision to change it."}, status=409)
        return Response({"source": source, "digest": digest, "revision": draft.revision})

    def record(self, request, draft):
        form = RunResult(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        approval = get_object_or_404(draft.approvals, revision=data["revision"], digest=data["digest"])
        existing = RegressionExecution.objects.filter(request_id=data["request_id"]).first()
        if existing:
            if existing.approval_id != approval.pk or existing.run.executor_id != request.user.pk:
                return Response({"detail": "Run identifier already used."}, status=409)
            return Response({"id": existing.run_id})
        passed, failed = data["status"] == "passed", data["status"] == "failed"
        test_name = f"test_noir_draft_{draft.pk}_r{approval.revision}"
        try:
            with transaction.atomic():
                run = TestRun.objects.create(project=self.project, executor=request.user, suite_name=test_name,
                    commit=data["commit"], environment=data.get("environment", ""), dirty=data["dirty"],
                    series=data.get("series", str(data["request_id"])), attempt=data["attempt"],
                    command="pytest " + test_name, total_tests=1, passed_tests=int(passed), failed_tests=int(failed),
                    duration_ms=data["duration_ms"], status=data["status"], logs=redact(data["output"]))
        except IntegrityError:
            if TestRun.objects.filter(project=self.project, commit=data["commit"], environment=data.get("environment", ""),
                                      series=data.get("series", str(data["request_id"])), attempt=data["attempt"]).exists():
                return Response({"detail": "This run series already contains that attempt."}, status=409)
            raise
        TestCaseResult.objects.create(run=run, test_id=test_name, outcome=data["status"],
                                      message=run.logs, duration_ms=data["duration_ms"])
        RegressionExecution.objects.create(run=run, approval=approval, request_id=data["request_id"],
                                           commit=data["commit"], dirty=data["dirty"])
        try:
            from apps.telemetry.pipeline import TelemetryIngestionPipeline

            TelemetryIngestionPipeline().rebuild_summary_for_run(
                project=self.project,
                run=run,
                fault_injection=draft.fault,
                extra_payload={"expected_behavior": (approval.snapshot or {}).get("content", {}).get("assertion", "")},
            )
        except Exception:
            pass
        return Response({"id": run.pk}, status=201)

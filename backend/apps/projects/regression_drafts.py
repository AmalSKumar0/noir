"""Reviewable regression test drafts grounded in one failed report criterion using deterministic templates."""

from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.intelligence.redaction import redact_sensitive as redact
from apps.intelligence.templates import TemplateInputRequired, generate_fault_criterion_draft

from .chaos_reporting import generate_experiment_report
from .models import FaultInjection, RegressionTestDraft
from .views import get_project_with_permission


class DraftContent(serializers.Serializer):
    setup = serializers.CharField(max_length=3000)
    action = serializers.CharField(max_length=3000)
    assertion = serializers.CharField(max_length=3000)
    evidence_references = serializers.ListField(
        child=serializers.CharField(max_length=64), min_length=1, max_length=12
    )
    open_questions = serializers.ListField(
        child=serializers.CharField(max_length=500), max_length=10
    )

    def validate_evidence_references(self, refs):
        required = {
            self.context["expected_ref"],
            *(key for key in self.context["evidence"] if key.startswith("decision_")),
        }
        if set(refs) - self.context["evidence"].keys() or not required.issubset(refs):
            raise ValidationError("Cite the expectation and use only supplied evidence references.")
        return list(dict.fromkeys(refs))


class DraftRequest(serializers.Serializer):
    criterion_index = serializers.IntegerField(min_value=0)
    criterion = serializers.CharField(max_length=4000)
    expected_behavior = serializers.CharField(max_length=2000, required=False, allow_blank=True)


class DraftEdit(serializers.Serializer):
    criterion_index = serializers.IntegerField(min_value=0)
    revision = serializers.IntegerField(min_value=1)


def generate_content(evidence, expected_ref):
    """Generate a structured draft via deterministic templates (no external LLM calls)."""
    raw = generate_fault_criterion_draft(evidence, expected_ref)
    result = DraftContent(data=raw, context={"evidence": evidence, "expected_ref": expected_ref})
    result.is_valid(raise_exception=True)
    return result.validated_data


def serialize(draft):
    return {
        "criterion_index": draft.criterion_index,
        "revision": draft.revision,
        "evidence": draft.evidence,
        "content": draft.content,
    }


class ProjectScopedView(APIView):
    permission_classes = [IsAuthenticated]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        project, error = get_project_with_permission(kwargs["identifier"], request.user)
        if error is not None:
            from rest_framework.exceptions import NotFound, PermissionDenied

            raise (NotFound if error.status_code == 404 else PermissionDenied)(error.data["detail"])
        self.project = project


class DraftSourceView(ProjectScopedView):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if "fault_id" in kwargs:
            self.source = get_object_or_404(FaultInjection, pk=kwargs["fault_id"], project=self.project)
        else:
            self.source = get_object_or_404(self.project.test_requirements, pk=kwargs["requirement_id"])


class TestDraftView(DraftSourceView):
    def get(self, request, **kwargs):
        return Response([serialize(draft) for draft in self.source.test_drafts.order_by("criterion_index")])

    def post(self, request, **kwargs):
        form = DraftRequest(data=request.data)
        form.is_valid(raise_exception=True)
        index = form.validated_data["criterion_index"]
        hypothesis = generate_experiment_report(self.source)["hypothesis"]
        criteria = hypothesis.get("criteria_evaluated") or []
        if index >= len(criteria) or criteria[index].get("passed") is not False:
            raise ValidationError({"detail": "Select a failed criterion from the report."})
        criterion = criteria[index]
        if criterion["criterion"].strip() != form.validated_data["criterion"]:
            return Response({"detail": "The criterion has changed. Reload the report."}, status=409)
        existing = self.source.test_drafts.filter(criterion_index=index).first()
        if existing:
            return Response(serialize(existing))

        evidence = {
            "criterion": redact(criterion["criterion"]),
            "actual": redact(criterion.get("actual") or ""),
            "observed_behavior": redact(hypothesis.get("observed_behavior") or ""),
            "fault_type": self.source.fault_type,
        }
        for ref, value in (
            ("criterion_expected", criterion.get("expected")),
            ("report_expected", hypothesis.get("expected_behavior")),
        ):
            if value and str(value).strip().lower() not in {"", "n/a", "unknown", "unspecified"}:
                evidence[ref] = redact(value)
        expected_ref = next(
            (ref for ref in ("criterion_expected", "report_expected") if ref in evidence),
            "developer_expected",
        )
        if expected_ref == "developer_expected":
            expectation = form.validated_data.get("expected_behavior")
            if not expectation:
                return Response(
                    {
                        "code": "expected_behavior_required",
                        "detail": "Supply the intended behavior for this criterion.",
                    },
                    status=400,
                )
            evidence[expected_ref] = redact(expectation)
        # Only measurement parameters are needed. Omit targets, URLs, headers and raw logs.
        for field in (
            "duration",
            "latency_ms",
            "delay_ms",
            "loss_percent",
            "cpu_percent",
            "memory_mb",
            "timeout",
            "rto_target_seconds",
        ):
            value = (self.source.parameters or {}).get(field)
            if type(value) in (float, int):
                evidence["parameters." + field] = str(value)
        try:
            content = generate_content(evidence, expected_ref)
        except TemplateInputRequired as exc:
            return Response(
                {
                    "code": exc.code,
                    "detail": exc.detail,
                    "supported_templates": exc.supported_templates,
                },
                status=400,
            )
        draft, created = RegressionTestDraft.objects.get_or_create(
            fault=self.source,
            criterion_index=index,
            defaults={"content": content, "evidence": evidence},
        )
        return Response(serialize(draft), status=201 if created else 200)

    def patch(self, request, **kwargs):
        form = DraftEdit(data=request.data)
        form.is_valid(raise_exception=True)
        draft = get_object_or_404(
            self.source.test_drafts, criterion_index=form.validated_data["criterion_index"]
        )
        expected_ref = next(
            (
                ref
                for ref in ("criterion_expected", "report_expected", "developer_expected", "requirement_excerpt")
                if ref in (draft.evidence or {})
            ),
            None,
        )
        if expected_ref is None:
            return Response(
                {"detail": "This draft is missing its source expectation and cannot be edited."}, status=409
            )
        content = DraftContent(
            data=request.data.get("content"),
            context={"evidence": draft.evidence, "expected_ref": expected_ref},
        )
        content.is_valid(raise_exception=True)
        revision = form.validated_data["revision"]
        updated = RegressionTestDraft.objects.filter(pk=draft.pk, revision=revision).update(
            content=content.validated_data, revision=revision + 1
        )
        if not updated:
            return Response(
                {"detail": "Another edit was saved. Reopen the draft before saving again."}, status=409
            )
        draft.refresh_from_db()
        return Response(serialize(draft))

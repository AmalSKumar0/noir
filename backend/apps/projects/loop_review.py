"""Deterministic local controller endpoint for evaluating recorded approved regression attempts."""

from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.response import Response

from apps.intelligence.contracts import SafetyStatus
from apps.intelligence.controller import DeterministicExecutionController
from apps.intelligence.policies import MAX_APPROVED_BUDGET

from .models import RegressionExecution
from .regression_drafts import DraftSourceView


class LoopEvaluationRequest(serializers.Serializer):
    limit = serializers.IntegerField(min_value=1, max_value=MAX_APPROVED_BUDGET)
    run_id = serializers.IntegerField(min_value=1)
    cancellation_requested = serializers.BooleanField(required=False, default=False)
    safety_status = serializers.ChoiceField(choices=SafetyStatus.ALL, required=False, default=SafetyStatus.SAFE)
    safety_reason = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")


class LoopReview(DraftSourceView):
    """Evaluates a recorded regression attempt using deterministic Noir-Policy rules."""

    def post(self, request, index, **kwargs):
        form = LoopEvaluationRequest(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data

        draft = get_object_or_404(self.source.test_drafts, criterion_index=index)
        row = get_object_or_404(
            RegressionExecution.objects.select_related("run", "approval", "decision_record"),
            approval__draft=draft,
            run_id=data["run_id"],
            run__executor=request.user,
        )

        # Idempotent return of persisted Phase 7 decision record if already evaluated.
        if hasattr(row, "decision_record") and row.decision_record is not None:
            return Response(row.decision_record.to_api_payload())

        # Preserve historical Phase 6 AI reviews untouched if present without a decision_record.
        if row.insight:
            return Response({**row.insight, "legacy_review": True})

        controller = DeterministicExecutionController()
        decision_record = controller.evaluate_regression_execution(
            project=self.project,
            regression_execution=row,
            max_attempts=data["limit"],
            safety_status=data["safety_status"],
            safety_reason=data["safety_reason"],
            cancellation_requested=data["cancellation_requested"],
        )
        return Response(decision_record.to_api_payload())

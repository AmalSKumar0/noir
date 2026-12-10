"""API views exposing Noir Intelligence Engine status and persisted decision history."""

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.projects.views import get_project_with_permission

from .contracts import DecisionAction
from .interfaces import default_registry
from .models import ExecutionDecision


class ProjectIntelligenceView(APIView):
    permission_classes = [IsAuthenticated]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        project, error = get_project_with_permission(kwargs["identifier"], request.user)
        if error is not None:
            from rest_framework.exceptions import NotFound, PermissionDenied

            raise (NotFound if error.status_code == 404 else PermissionDenied)(error.data["detail"])
        self.project = project


class IntelligenceEngineStatusView(ProjectIntelligenceView):
    """Returns deterministic engine status, model unavailability, and policy capabilities."""

    def get(self, request, **kwargs):
        summary = default_registry.engine_status_summary(project_id=self.project.pk)
        recent_decisions = ExecutionDecision.objects.filter(project=self.project)
        latest = recent_decisions.first()
        summary["project_id"] = self.project.pk
        summary["enabled_decisions"] = list(DecisionAction.ENABLED_PHASE_7)
        summary["future_decisions"] = list(DecisionAction.FUTURE_ROADMAP)
        summary["recorded_decisions_count"] = recent_decisions.count()
        summary["latest_decision"] = latest.to_api_payload() if latest else None
        return Response(summary)


class IntelligenceDecisionListView(ProjectIntelligenceView):
    """Lists persisted execution decisions for a project."""

    def get(self, request, **kwargs):
        decisions = ExecutionDecision.objects.filter(project=self.project)[:50]
        return Response([item.to_api_payload() for item in decisions])

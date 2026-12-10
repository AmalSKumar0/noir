"""REST API views for automated testing campaigns, runner coordination, and reports."""

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.response import Response

from apps.projects.models import ApprovedRegressionTest
from apps.projects.regression_drafts import ProjectScopedView
from core.pagination import DefaultPagination

from .coordinator import CampaignOrchestrator, CoordinatorError
from .lifecycle import InvalidStateTransition
from .models import CampaignRunner, CampaignTestItem, TestingCampaign
from .reporting import generate_campaign_report
from .serializers import (
    AttemptResultSubmissionSerializer,
    CampaignCreateSerializer,
    CampaignEventSerializer,
    CampaignRunnerSerializer,
    CleanupVerificationSerializer,
    ExecutionAttemptSerializer,
    RunnerHeartbeatSerializer,
    TestingCampaignSerializer,
)


def _get_campaign(project, campaign_id) -> TestingCampaign:
    return get_object_or_404(
        TestingCampaign.objects.prefetch_related("items__approval__draft", "fault_leases"),
        pk=campaign_id,
        project=project,
    )


class CampaignListCreateView(ProjectScopedView):
    def get(self, request, **kwargs):
        CampaignOrchestrator().reclaim_expired_leases(project=self.project)
        qs = TestingCampaign.objects.filter(project=self.project).prefetch_related("items__approval__draft", "fault_leases")
        status_filter = request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        if "page" in request.query_params:
            paginator = DefaultPagination()
            page = paginator.paginate_queryset(qs, request, view=self)
            return paginator.get_paginated_response(TestingCampaignSerializer(page, many=True).data)
        return Response(TestingCampaignSerializer(qs[:50], many=True).data)

    @transaction.atomic
    def post(self, request, **kwargs):
        form = CampaignCreateSerializer(data=request.data, context={"project": self.project})
        form.is_valid(raise_exception=True)
        data = form.validated_data
        resolved_items = data.pop("resolved_items")
        data.pop("items", None)

        campaign = TestingCampaign.objects.create(
            project=self.project,
            created_by=request.user,
            **data,
        )
        item_objs = []
        for idx, approval, item_cfg in resolved_items:
            item_objs.append(
                CampaignTestItem(
                    campaign=campaign,
                    approval=approval,
                    order_index=idx,
                    mandatory=item_cfg.get("mandatory", True),
                    pinned_revision=approval.revision,
                    pinned_digest=approval.digest,
                    target_component=item_cfg.get("target_component", ""),
                    fault_config=item_cfg.get("fault_config") or {},
                    max_attempts=min(
                        item_cfg.get("max_attempts") or campaign.max_attempts_per_test,
                        campaign.max_attempts_per_test,
                    ),
                )
            )
        CampaignTestItem.objects.bulk_create(item_objs)
        campaign = _get_campaign(self.project, campaign.pk)
        return Response(TestingCampaignSerializer(campaign).data, status=status.HTTP_201_CREATED)


class CampaignApprovedTestsView(ProjectScopedView):
    """Lists all approved regression tests in the project eligible for campaign selection."""

    def get(self, request, **kwargs):
        fault_approvals = ApprovedRegressionTest.objects.filter(
            draft__fault__project=self.project
        ).select_related("draft__fault")
        req_approvals = ApprovedRegressionTest.objects.filter(
            draft__requirement__project=self.project
        ).select_related("draft__requirement")

        results = []
        for app in list(fault_approvals) + list(req_approvals):
            draft = app.draft
            results.append({
                "approval_id": app.pk,
                "test_id": f"test_noir_draft_{draft.pk}_r{app.revision}",
                "revision": app.revision,
                "digest": app.digest,
                "source_kind": "fault" if draft.fault_id else "requirement",
                "source_id": draft.fault_id or draft.requirement_id,
                "criterion_index": draft.criterion_index,
                "assertion": (app.snapshot or {}).get("content", {}).get("assertion", ""),
                "target": draft.fault.target if draft.fault_id else "",
            })
        results.sort(key=lambda r: r["approval_id"], reverse=True)
        return Response(results)


class CampaignDetailView(ProjectScopedView):
    def get(self, request, campaign_id, **kwargs):
        campaign = _get_campaign(self.project, campaign_id)
        CampaignOrchestrator().reclaim_expired_leases(project=self.project, campaign=campaign)
        campaign = _get_campaign(self.project, campaign_id)
        return Response(TestingCampaignSerializer(campaign).data)


class CampaignValidateView(ProjectScopedView):
    def post(self, request, campaign_id, **kwargs):
        campaign = _get_campaign(self.project, campaign_id)
        result = CampaignOrchestrator().validate_campaign(campaign, check_quotas=campaign.status == TestingCampaign.Status.DRAFT)
        return Response(result, status=status.HTTP_200_OK if result["valid"] else status.HTTP_400_BAD_REQUEST)


class CampaignStartView(ProjectScopedView):
    def post(self, request, campaign_id, **kwargs):
        campaign = _get_campaign(self.project, campaign_id)
        if campaign.status == TestingCampaign.Status.RUNNING:
            return Response(TestingCampaignSerializer(campaign).data)
        try:
            updated = CampaignOrchestrator().start_campaign(campaign, actor=request.user)
        except InvalidStateTransition as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        except CoordinatorError as exc:
            return Response({"code": exc.code, "detail": exc.detail}, status=exc.status_code)
        return Response(TestingCampaignSerializer(_get_campaign(self.project, updated.pk)).data)


class CampaignPauseView(ProjectScopedView):
    def post(self, request, campaign_id, **kwargs):
        campaign = _get_campaign(self.project, campaign_id)
        if campaign.status in (TestingCampaign.Status.PAUSING, TestingCampaign.Status.PAUSED):
            return Response(TestingCampaignSerializer(campaign).data)
        try:
            updated = CampaignOrchestrator().pause_campaign(
                campaign, actor=request.user, reason=str(request.data.get("reason") or "")
            )
        except InvalidStateTransition as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(TestingCampaignSerializer(_get_campaign(self.project, updated.pk)).data)


class CampaignResumeView(ProjectScopedView):
    def post(self, request, campaign_id, **kwargs):
        campaign = _get_campaign(self.project, campaign_id)
        if campaign.status == TestingCampaign.Status.RUNNING:
            return Response(TestingCampaignSerializer(campaign).data)
        try:
            updated = CampaignOrchestrator().resume_campaign(campaign, actor=request.user)
        except InvalidStateTransition as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_409_CONFLICT)
        except CoordinatorError as exc:
            return Response({"code": exc.code, "detail": exc.detail}, status=exc.status_code)
        return Response(TestingCampaignSerializer(_get_campaign(self.project, updated.pk)).data)


class CampaignCancelView(ProjectScopedView):
    def post(self, request, campaign_id, **kwargs):
        campaign = _get_campaign(self.project, campaign_id)
        updated = CampaignOrchestrator().cancel_campaign(
            campaign, actor=request.user, reason=str(request.data.get("reason") or "")
        )
        return Response(TestingCampaignSerializer(_get_campaign(self.project, updated.pk)).data)


class CampaignEmergencyStopView(ProjectScopedView):
    def post(self, request, campaign_id, **kwargs):
        campaign = _get_campaign(self.project, campaign_id)
        updated = CampaignOrchestrator().emergency_stop_campaign(
            campaign, actor=request.user, reason=str(request.data.get("reason") or "")
        )
        return Response(TestingCampaignSerializer(_get_campaign(self.project, updated.pk)).data)


class CampaignAttemptsView(ProjectScopedView):
    def get(self, request, campaign_id, **kwargs):
        campaign = _get_campaign(self.project, campaign_id)
        qs = campaign.attempts.all().order_by("created_at", "id")
        if "page" in request.query_params:
            paginator = DefaultPagination()
            page = paginator.paginate_queryset(qs, request, view=self)
            return paginator.get_paginated_response(ExecutionAttemptSerializer(page, many=True).data)
        return Response(ExecutionAttemptSerializer(qs[:200], many=True).data)


class CampaignEventsView(ProjectScopedView):
    def get(self, request, campaign_id, **kwargs):
        campaign = _get_campaign(self.project, campaign_id)
        qs = campaign.events.select_related("actor").all().order_by("created_at", "id")
        if "page" in request.query_params:
            paginator = DefaultPagination()
            page = paginator.paginate_queryset(qs, request, view=self)
            return paginator.get_paginated_response(CampaignEventSerializer(page, many=True).data)
        return Response(CampaignEventSerializer(qs[:200], many=True).data)


class CampaignReportView(ProjectScopedView):
    def get(self, request, campaign_id, **kwargs):
        campaign = _get_campaign(self.project, campaign_id)
        report = getattr(campaign, "report", None)
        if report is None or not campaign.is_terminal:
            report = generate_campaign_report(campaign)
        return Response(report.report_data)


class CampaignRunnerHeartbeatView(ProjectScopedView):
    def get(self, request, **kwargs):
        CampaignOrchestrator().reclaim_expired_leases(project=self.project)
        runners = CampaignRunner.objects.filter(project=self.project)[:50]
        return Response(CampaignRunnerSerializer(runners, many=True).data)

    def post(self, request, **kwargs):
        form = RunnerHeartbeatSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        runner = CampaignOrchestrator().register_or_heartbeat_runner(
            project=self.project,
            user=request.user,
            runner_uid=data["runner_uid"],
            name=data.get("name", ""),
            environment=data.get("environment", "development"),
            capabilities=data.get("capabilities") or {},
        )
        return Response(CampaignRunnerSerializer(runner).data)


class CampaignDispatchView(ProjectScopedView):
    def post(self, request, campaign_id, **kwargs):
        campaign = _get_campaign(self.project, campaign_id)
        runner_uid = str(request.data.get("runner_uid") or "")
        runner = None
        if runner_uid:
            runner = CampaignOrchestrator().register_or_heartbeat_runner(
                project=self.project,
                user=request.user,
                runner_uid=runner_uid,
                environment=campaign.environment,
                capabilities=request.data.get("capabilities") if isinstance(request.data.get("capabilities"), dict) else {},
            )
        payload = CampaignOrchestrator().dispatch_next_attempt(
            campaign=campaign,
            runner=runner,
            runner_identifier=runner_uid,
        )
        return Response(payload)


class CampaignAttemptAckView(ProjectScopedView):
    def post(self, request, campaign_id, attempt_uid, **kwargs):
        campaign = _get_campaign(self.project, campaign_id)
        lease_token = serializers.UUIDField().run_validation(request.data.get("lease_token"))
        runner_uid = str(request.data.get("runner_uid") or "")
        try:
            attempt = CampaignOrchestrator().acknowledge_attempt(
                campaign=campaign,
                attempt_uid=attempt_uid,
                lease_token=str(lease_token),
                runner_uid=runner_uid,
            )
        except CoordinatorError as exc:
            return Response({"code": exc.code, "detail": exc.detail}, status=exc.status_code)
        return Response(ExecutionAttemptSerializer(attempt).data)


class CampaignAttemptResultView(ProjectScopedView):
    def post(self, request, campaign_id, attempt_uid, **kwargs):
        campaign = _get_campaign(self.project, campaign_id)
        form = AttemptResultSubmissionSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        try:
            result = CampaignOrchestrator().submit_attempt_result(
                campaign=campaign,
                attempt_uid=attempt_uid,
                lease_token=str(form.validated_data["lease_token"]),
                payload=form.validated_data,
                user=request.user,
            )
        except CoordinatorError as exc:
            return Response({"code": exc.code, "detail": exc.detail}, status=exc.status_code)
        return Response(result, status=status.HTTP_200_OK if result.get("idempotent") else status.HTTP_201_CREATED)


class CampaignCleanupVerifyView(ProjectScopedView):
    def post(self, request, campaign_id, **kwargs):
        campaign = _get_campaign(self.project, campaign_id)
        form = CleanupVerificationSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        lease = CampaignOrchestrator().verify_fault_cleanup(
            campaign=campaign,
            fault_lease_id=data["fault_lease_id"],
            verified=data["verified"],
            runner_uid=data.get("runner_uid", ""),
            details=data.get("details") or {},
        )
        return Response({
            "fault_lease_id": lease.pk,
            "status": lease.status,
            "campaign_status": TestingCampaign.objects.get(pk=campaign.pk).status,
            "cleanup_status": TestingCampaign.objects.get(pk=campaign.pk).cleanup_status,
        })


class CampaignReconcileView(ProjectScopedView):
    def post(self, request, **kwargs):
        summary = CampaignOrchestrator().reclaim_expired_leases(project=self.project)
        return Response(summary)

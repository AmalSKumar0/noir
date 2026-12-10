
from django.urls import include, path
from .views import (
    ProjectListView,
    ProjectCreateAPIView,
    MyProjectListView,
    ProjectDetailView,
    CliProjectDetailView,
    TestRunListCreateView,
    TestRunDetailView,
    ProjectProfileUpdateAPIView,
    StreamProjectLogsAPIView,
    ProjectStreamStatusAPIView,
    ProjectFaultListCreateAPIView,
    ProjectFaultPendingAPIView,
    ProjectFaultDetailAPIView,
    ProjectFaultCancelAPIView,
    ProjectFaultClaimAPIView,
    ProjectFaultReportAPIView,
    ProjectFaultLogsAPIView,
    ProjectFaultAppendLogAPIView,
    ProjectFaultLogsBatchAPIView,
    ProjectFaultStatusAPIView,
    ProjectContainersAPIView,
    ProjectChaosCollectiveReportAPIView,
)

from .regression_drafts import TestDraftView
from .loop_review import LoopReview
from .regression_execution import RegressionPilotView

from .requirements import RequirementList, RequirementDetail, RequirementDrafts
from .case_history import JUnitImport, FlakyCandidates, CaseRunDetail, FailureGroups
from .pr_selection import PullRequestTestSelectionView
from .experiment_recommendations import ExperimentRecommendationsView

urlpatterns = [
    path("<str:identifier>/intelligence/", include("apps.intelligence.urls")),
    path("<str:identifier>/campaigns/", include("apps.campaigns.urls")),
    path("<str:identifier>/telemetry/", include("apps.telemetry.urls")),
    path("<str:identifier>/lab/", include("apps.lab.urls")),
    path("<str:identifier>/ml/", include("apps.ml_models.urls")),
    path("<str:identifier>/case-history/junit/", JUnitImport.as_view()),
    path("<str:identifier>/case-history/candidates/", FlakyCandidates.as_view()),
    path("<str:identifier>/case-history/failure-groups/", FailureGroups.as_view()),
    path("<str:identifier>/case-history/runs/<int:run_id>/", CaseRunDetail.as_view()),
    path("<str:identifier>/test-selection/", PullRequestTestSelectionView.as_view()),
    path("<str:identifier>/experiment-recommendations/", ExperimentRecommendationsView.as_view()),
    path("<str:identifier>/requirements/", RequirementList.as_view()),
    path("<str:identifier>/requirements/<int:requirement_id>/", RequirementDetail.as_view()),
    path("<str:identifier>/requirements/<int:requirement_id>/test-drafts/", RequirementDrafts.as_view()),
    path("<str:identifier>/requirements/<int:requirement_id>/test-drafts/<int:index>/pilot/", RegressionPilotView.as_view()),
    path("<str:identifier>/requirements/<int:requirement_id>/test-drafts/<int:index>/pilot/review/", LoopReview.as_view()),
    path("<str:identifier>/requirements/<int:requirement_id>/test-drafts/<int:index>/pilot/decide/", LoopReview.as_view()),
    path("<str:identifier>/faults/<int:fault_id>/test-drafts/<int:index>/pilot/", RegressionPilotView.as_view(), name="regression_pilot"),
    path("<str:identifier>/faults/<int:fault_id>/test-drafts/<int:index>/pilot/review/", LoopReview.as_view()),
    path("<str:identifier>/faults/<int:fault_id>/test-drafts/<int:index>/pilot/decide/", LoopReview.as_view()),
    path("<str:identifier>/faults/<int:fault_id>/test-drafts/", TestDraftView.as_view(), name="fault_test_drafts"),
    path("all/", ProjectListView.as_view()),
    path("create/", ProjectCreateAPIView.as_view()),
    path("my/", MyProjectListView.as_view()),
    path("<int:pk>/", ProjectDetailView.as_view()),
    path("connection-id/<str:connection_code>/", CliProjectDetailView.as_view()),
    path("<str:identifier>/profile/", ProjectProfileUpdateAPIView.as_view(), name="project_profile_update"),
    path("<str:identifier>/containers/", ProjectContainersAPIView.as_view(), name="project_containers"),
    path("<str:identifier>/stream-logs/", StreamProjectLogsAPIView.as_view(), name="project_stream_logs"),
    path("<str:identifier>/stream-status/", ProjectStreamStatusAPIView.as_view(), name="project_stream_status"),
    path("<str:identifier>/faults/", ProjectFaultListCreateAPIView.as_view(), name="project_faults_list_create"),
    path("<str:identifier>/faults/pending/", ProjectFaultPendingAPIView.as_view(), name="project_faults_pending"),
    path("<str:identifier>/faults/<int:fault_id>/", ProjectFaultDetailAPIView.as_view(), name="project_fault_detail"),
    path("<str:identifier>/faults/<int:fault_id>/claim/", ProjectFaultClaimAPIView.as_view(), name="project_fault_claim"),
    path("<str:identifier>/faults/<int:fault_id>/report/", ProjectFaultReportAPIView.as_view(), name="project_fault_report"),
    path("<str:identifier>/faults/<int:fault_id>/cancel/", ProjectFaultCancelAPIView.as_view(), name="project_fault_cancel"),
    path("<str:identifier>/faults/<int:fault_id>/logs/", ProjectFaultLogsAPIView.as_view(), name="project_fault_logs"),
    path("<str:identifier>/faults/<int:fault_id>/logs/batch/", ProjectFaultLogsBatchAPIView.as_view(), name="project_fault_logs_batch"),
    path("<str:identifier>/faults/<int:fault_id>/log/", ProjectFaultAppendLogAPIView.as_view(), name="project_fault_append_log"),
    path("<str:identifier>/faults/<int:fault_id>/status/", ProjectFaultStatusAPIView.as_view(), name="project_fault_status"),
    path("<str:identifier>/chaos/collective-report/", ProjectChaosCollectiveReportAPIView.as_view(), name="project_chaos_collective_report"),
    path("test-runs/", TestRunListCreateView.as_view(), name="test_runs_list_create"),
    path("test-runs/<int:pk>/", TestRunDetailView.as_view(), name="test_run_detail"),
]



# Implementation baseline

Discovery started on main at `909e54cfbcb12e85d69bf05788192b71ffbcefa5`. The supplied audit and the earlier breakpoint work were already in the working tree. The initial SQLite test database was disposable. The existing development database was opened in read-only mode for aggregate integrity checks. Initial free space was 287 GiB on the workspace and 7.4 GiB in /tmp.

## Current execution paths

```mermaid
flowchart LR
    CLI[Go CLI] --> API[Django REST]
    UI[React frontend] --> API
    API --> Campaign[Campaign orchestrator]
    Campaign --> Arbiter[Adaptive decision arbiter]
    Arbiter --> Predict[Noir-Predict]
    API --> Lab[Shop lab runner]
    Lab --> Features[Telemetry extractor]
    Lab --> Dataset[Lab dataset version]
    Dataset --> Training[Local sklearn training]
    Training --> Registry[SQL registry and JSON artifacts]
    Registry --> Predict
    Registry --> Detect[Noir-Detect]
    API --> Pilot[Approved regression and loop review]
    CLI --> Sandbox[Local Docker regression sandbox]
    API --> Breakpoint[In-process breakpoint campaign]
```

The pilot and campaign still have separate decision pipelines. The breakpoint search calls the shop fixture directly. Real application training, governed diagnosis, continuous learning and production measurements remain open.

## Django inventory

### accounts

Migrations: 12. Models: User, SocialAuth, CompanyProfile, CompanyDeveloperRequest, Notification, DeveloperTeam.

Routes relative to the app mount in the URL configuration

- `register/`
- `register/company/`
- `company/me/`
- `admin/companies/`
- `admin/companies/<int:pk>/`
- `login/`
- `token/refresh/`
- `logout/`
- `api-auth`
- `github/login/`
- `github/login/callback/`
- `google/login/`
- `google/login/callback/`
- `common-auth/callback/`
- `me/`
- `profile/`
- `company/available-developers/`
- `company/developer-requests/`
- `company/developer-requests/<int:pk>/cancel/`
- `company/developers/`
- `company/developers/<int:pk>/`
- `developer/company-requests/`
- `developer/company-requests/<int:pk>/respond/`
- `notifications/`
- `notifications/unread-count/`
- `notifications/read-all/`
- `notifications/<int:pk>/read/`
- `notifications/<int:pk>/`
- `company/teams/`
- `company/teams/<int:pk>/`
- `organization/`

### campaigns

Migrations: 2. Models: TestingCampaign, CampaignTestItem, CampaignRunner, ExecutionAttempt, ActiveFaultLease, CampaignEvent, CampaignReport.

Routes relative to the app mount in the URL configuration

- ``
- `approved-tests/`
- `reconcile/`
- `runners/heartbeat/`
- `<int:campaign_id>/`
- `<int:campaign_id>/validate/`
- `<int:campaign_id>/start/`
- `<int:campaign_id>/pause/`
- `<int:campaign_id>/resume/`
- `<int:campaign_id>/cancel/`
- `<int:campaign_id>/emergency-stop/`
- `<int:campaign_id>/attempts/`
- `<int:campaign_id>/events/`
- `<int:campaign_id>/report/`
- `<int:campaign_id>/dispatch/`
- `<int:campaign_id>/attempts/<uuid:attempt_uid>/ack/`
- `<int:campaign_id>/attempts/<uuid:attempt_uid>/result/`
- `<int:campaign_id>/cleanup/verify/`

### cli

Migrations: 0. Models: none in models.py.

Routes relative to the app mount in the URL configuration

- `install.sh`
- `install.ps1`
- `downloads/<str:filename>`

### intelligence

Migrations: 1. Models: ExecutionDecision.

Routes relative to the app mount in the URL configuration

- `status/`
- `decisions/`

### lab

Migrations: 1. Models: LabExperimentRun, LabDatasetVersion.

Routes relative to the app mount in the URL configuration

- `scenarios/`
- `breakpoint/`
- `campaigns/`
- `datasets/`
- `datasets/<int:dataset_id>/validate/`
- `datasets/<int:dataset_id>/export/`

### ml_models

Migrations: 1. Models: RegisteredModel, ModelPromotionEvent, ShadowPredictionRecord, ModelDriftReport, AdaptivePolicy, AdaptiveDecisionRecord, AdaptiveSimulationResult, AnomalyBaseline, AnomalyEvent.

Routes relative to the app mount in the URL configuration

- `models/`
- `models/train/`
- `models/compare/`
- `models/rollback/`
- `models/predict/`
- `models/<int:model_id>/`
- `models/<int:model_id>/transition/`
- `models/<int:model_id>/monitor/`
- `policies/`
- `policies/simulate/`
- `policies/evaluate/`
- `anomalies/`
- `anomalies/<int:event_id>/action/`

### projects

Migrations: 13. Models: Framework, Project, ProjectProfile, TestRun, TestCaseResult, PullRequestTestSelection, FaultInjection, FaultInjectionLog, TestRequirement, RegressionTestDraft, ApprovedRegressionTest, RegressionExecution.

Routes relative to the app mount in the URL configuration

- `<str:identifier>/intelligence/`
- `<str:identifier>/campaigns/`
- `<str:identifier>/telemetry/`
- `<str:identifier>/lab/`
- `<str:identifier>/ml/`
- `<str:identifier>/case-history/junit/`
- `<str:identifier>/case-history/candidates/`
- `<str:identifier>/case-history/failure-groups/`
- `<str:identifier>/case-history/runs/<int:run_id>/`
- `<str:identifier>/test-selection/`
- `<str:identifier>/experiment-recommendations/`
- `<str:identifier>/requirements/`
- `<str:identifier>/requirements/<int:requirement_id>/`
- `<str:identifier>/requirements/<int:requirement_id>/test-drafts/`
- `<str:identifier>/requirements/<int:requirement_id>/test-drafts/<int:index>/pilot/`
- `<str:identifier>/requirements/<int:requirement_id>/test-drafts/<int:index>/pilot/review/`
- `<str:identifier>/requirements/<int:requirement_id>/test-drafts/<int:index>/pilot/decide/`
- `<str:identifier>/faults/<int:fault_id>/test-drafts/<int:index>/pilot/`
- `<str:identifier>/faults/<int:fault_id>/test-drafts/<int:index>/pilot/review/`
- `<str:identifier>/faults/<int:fault_id>/test-drafts/<int:index>/pilot/decide/`
- `<str:identifier>/faults/<int:fault_id>/test-drafts/`
- `all/`
- `create/`
- `my/`
- `<int:pk>/`
- `connection-id/<str:connection_code>/`
- `<str:identifier>/profile/`
- `<str:identifier>/containers/`
- `<str:identifier>/stream-logs/`
- `<str:identifier>/stream-status/`
- `<str:identifier>/faults/`
- `<str:identifier>/faults/pending/`
- `<str:identifier>/faults/<int:fault_id>/`
- `<str:identifier>/faults/<int:fault_id>/claim/`
- `<str:identifier>/faults/<int:fault_id>/report/`
- `<str:identifier>/faults/<int:fault_id>/cancel/`
- `<str:identifier>/faults/<int:fault_id>/logs/`
- `<str:identifier>/faults/<int:fault_id>/logs/batch/`
- `<str:identifier>/faults/<int:fault_id>/log/`
- `<str:identifier>/faults/<int:fault_id>/status/`
- `<str:identifier>/chaos/collective-report/`
- `test-runs/`
- `test-runs/<int:pk>/`

### telemetry

Migrations: 1. Models: TelemetryObservation, ObservationWindowRecord, ExecutionTelemetrySummary, TelemetryBaseline, BaselineComparison, StructuredLogEvent, TelemetryDatasetExport.

Routes relative to the app mount in the URL configuration

- `ingest/`
- `runs/<int:run_id>/`
- `campaigns/<int:campaign_id>/`
- `windows/`
- `baselines/`
- `logs/`
- `quality/`
- `features/<int:run_id>/`
- `datasets/export/`

### users

Migrations: 0. Models: none in models.py.

Routes relative to the app mount in the URL configuration

- `all/`
- `<int:pk>/`

## CLI, frontend and operational interfaces

Go command sources

- `cli/cmd/analyze.go`
- `cli/cmd/campaign.go`
- `cli/cmd/config.go`
- `cli/cmd/connect.go`
- `cli/cmd/disconnect.go`
- `cli/cmd/doctor.go`
- `cli/cmd/execution_result.go`
- `cli/cmd/fault.go`
- `cli/cmd/lab.go`
- `cli/cmd/login.go`
- `cli/cmd/logout.go`
- `cli/cmd/ml_commands.go`
- `cli/cmd/recommend.go`
- `cli/cmd/regression.go`
- `cli/cmd/regression_sandbox.go`
- `cli/cmd/root.go`
- `cli/cmd/run.go`
- `cli/cmd/scan.go`
- `cli/cmd/status.go`
- `cli/cmd/sync.go`
- `cli/cmd/test.go`
- `cli/cmd/whoami.go`

Frontend workspaces

- `frontend/src/components/AnomalyWorkspace.tsx`
- `frontend/src/components/CampaignWorkspace.tsx`
- `frontend/src/components/ModelRegistryWorkspace.tsx`
- `frontend/src/components/NoirLabWorkspace.tsx`
- `frontend/src/components/RequirementsWorkspace.tsx`
- `frontend/src/components/TelemetryWorkspace.tsx`

Web route definitions

- `frontend/src/App.tsx`

Fault executors

- `cli/internal/faults/executors/network.go`
- `cli/internal/faults/executors/restart.go`
- `cli/internal/faults/executors/stop.go`
- `cli/internal/faults/executors/stress.go`

Repository workflows

- `.github/workflows/deploy-backend-aws.yml`
- `.github/workflows/verify.yml`

Compose definitions

- `backend/docker-compose.prod.yml`
- `backend/docker-compose.yml`
- `noir-lab/docker-compose.yml`


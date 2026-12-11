# Noir — Complete AI and Intelligent Reliability Capability Audit

> **Audit Scope & Basis:** Full recursive source, configuration, database metadata (`backend/dev.sqlite3`), CI/CD, test suite, and safe runtime audit of the Noir repository on branch `main` at commit `909e54cfbcb12e85d69bf05788192b71ffbcefa5` (including working-tree Noir-Explore breakpoint campaign files). No application source files, configurations, or environments were modified during this audit.

---

## Section 1 — Executive Summary

| Audit Metric | Value |
|---|---|
| **Audit Date** | 2026-12-11 |
| **Git Branch** | `main` |
| **Commit Hash** | `909e54cfbcb12e85d69bf05788192b71ffbcefa5` (with uncommitted breakpoint campaign changes in `apps/lab`, `cli/cmd/lab.go`, `noir-lab/`, `docs/lab-breakpoint-campaigns.md`) |
| **Repository Components Inspected** | `backend/` (`accounts`, `users`, `cli`, `projects`, `intelligence`, `campaigns`, `telemetry`, `lab`, `ml_models`, `core`, `backend`, `seed_production_demo.py`, `dev.sqlite3`), `cli/` (`cmd/`, `internal/`), `frontend/src/` (`pages/`, `components/`, `utils/`, `context/`), `noir-lab/`, `docs/`, `documentation/`, `test/`, `.github/workflows/`, `scripts/` |
| **Total Mandatory Features Audited** | 562 (`A01`–`W29`, including `S01`–`S31`) |
| **Additional Discovered Features** | 12 (`X001`–`X012`) |
| **Total `PRESENT` Features** | 331 |
| **Total `PARTIAL` Features** | 158 |
| **Total `NOT_PRESENT` (Missing) Features** | 64 |
| **Total `PLACEHOLDER` Features** | 0 |
| **Total `DISCONNECTED` Features** | 0 |
| **Total `BROKEN` Features** | 9 |
| **Runtime-Verified Features (`VERIFIED_RUNTIME`)** | 35 |
| **Test-Verified Features (`VERIFIED_TESTS`)** | 411 |
| **Static-Only Verified Features (`STATIC_VERIFIED`)** | 115 |
| **Verification-Blocked Features (`BLOCKED`)** | 1 |
| **Failed / Not-Tested Features (`FAILED` / `NOT_TESTED`)** | 0 / 0 |
| **Overall Implementation Coverage (`PRESENT / Total × 100`)** | **58.9%** (331 / 562) |
| **Overall Verification Coverage (`(VERIFIED_RUNTIME + VERIFIED_TESTS) / Total × 100`)** | **79.4%** (446 / 562) |

### Major Strengths

1. **Zero External AI Dependencies & Deterministic Safety Core**: Noir has zero OpenAI, Anthropic, Gemini, Groq, or Ollama runtime calls. All deterministic regression drafting templates (`intelligence/templates.py`), safety precedence (`NoirPolicyEngine`), chaos reporting (`chaos_reporting.py`), and ML training/inference (`scikit-learn` + pure-NumPy JSON scoring in `ml_models/`) run 100% locally and offline.
2. **Genuine Classical ML & Statistical Infrastructure (`apps/ml_models`, `apps/telemetry`, `apps/lab`)**: Unlike typical prototype platforms, Noir genuinely implements leakage-checked chronological group-splitting (`LabDatasetBuilder`), `LogisticRegression` + `PlattCalibrator` (`Noir-Predict`), `IsolationForest` + MAD/IQR contextual baselines (`Noir-Detect`), 4 statistical/rule baselines (`baselines.py`), SHA-256 pure-JSON model serialization (`artifacts.py`), PSI/KS drift monitoring (`drift.py`, `monitoring.py`), atomic champion/challenger registry transitions (`registry.py`), and time-uniform alpha-spending stopping bounds (`statistical_evidence.py`).
3. **Production-Grade Campaign State Machine (`apps/campaigns`)**: Lease-fenced `CampaignOrchestrator` (`select_for_update()`), atomic `ExecutionBudgetManager`, decoupled `CampaignSafetyEngine`, stale-runner reconciliation, and cleanup-gated pause/resume/emergency-stop controls pass all 11 backend campaign tests and 3 CLI campaign tests.
4. **Scientific Measurement Integrity**: Dual Go/Python statistical engines enforce P95 (`n >= 10`) / P99 (`n >= 20`) sample gating, strict null-preservation (never fabricating `0.0`), and consecutive healthy recovery streaks.
5. **Reproducible Breakpoint Discovery (`Noir-Explore` in Noir Lab)**: `noir-lab/breakpoint_campaign.py` accurately executes 1D secant-interpolation + midpoint fallback + combination attribution controls (`requires_combination_in_trials`), reproducing the exact documented `130 ms` / `140 ms` boundary (`59.5 ms` / `62.0 ms`, controls `27.0 ms` and `37.0 ms`).

### Major Weaknesses

1. **Split & Partially Disconnected Intelligence Architecture**:
   - `DeterministicExecutionController` (`apps/intelligence/controller.py` used by `noir regression --ai-loop` and `LoopReview`) only queries `DeterministicUnavailableProvider` and never connects to `NoirPredictPredictor` or `ExecutionTelemetrySummary`.
   - `CampaignCreateSerializer` (`apps/campaigns/serializers.py:27-53`) omits `execution_mode`, `adaptive_policy`, and `pinned_model`, making it impossible for API, CLI (`noir campaign create --mode`), or frontend users to create `ML_ADAPTIVE` / `STATISTICAL_ADAPTIVE` campaigns without editing the database directly.
   - `Noir-Diagnose`, `Noir-Plan` (ML), and `Noir-Learn` (continuous learning) are **not implemented** — existing only as string constants in `intelligence/contracts.py`.
2. **Lab-Only ML & Breakpoint Scope (Sim-to-Real Gap)**:
   - `Noir-Predict` and `Noir-Detect` train **exclusively** on synthetic `LabDatasetVersion` data from Noir Lab's single Python `shop_service.py` fixture, never on real-application `TelemetryDatasetExport`s.
   - `noir-lab/breakpoint_campaign.py` probes `_simulate_dependency` in-process using modeled linear sleep math (`2.0 + 25*w + 0.25*d`), not real HTTP servers, Docker `tc netem`/`stress-ng`, or traffic-window percentiles.
3. **Broken Frontend Mutation Headers & Residual Mock Fallbacks**:
   - `AnomalyWorkspace.tsx`, `ModelRegistryWorkspace.tsx`, and `NoirLabWorkspace.tsx` omit `'Content-Type': 'application/json'` on `POST` calls through `apiFetch`, causing DRF `JSONParser` to reject browser actions (`Train`, `Approve`, `Shadow`, `Deploy`, `Quarantine`, `Simulate`, `Anomaly Action`, `Run Lab`, `Build Dataset`) with HTTP `415`.
   - `AdminDashboard.tsx`, `AdminManageUsers.tsx`, `CompanyProjectDetail.tsx`, `ProjectAnalyticsPage.tsx`, and `ChaosExperimentReportPage.tsx` still contain hardcoded fallback mocks on error/null states.
4. **CLI Bugs & Stale Binary**:
   - `noir model list` (`cli/cmd/ml_commands.go:23,46,79,192`) shares the `&capability` variable with `trainCmd`/`rollbackCmd`, silently filtering out `Noir-Detect` models by default.
   - `noir test` and `noir run` omit `'status'` on `POST /api/project/test-runs/`, causing failed runs to record as `status='passed'`.
   - Prebuilt `./cli/noir` and `~/.local/bin/noir` lack the new `noir lab breakpoint` subcommand present in uncommitted `cli/cmd/lab.go`.
5. **Security & CI Gaps**:
   - `CompanyProfileSerializer` leaves `status` writable, enabling pending/rejected companies to self-approve via `PATCH /api/accounts/company/me/`.
   - `RegisterView.post` allows setting a password on an existing OAuth user's email without email verification.
   - `.github/workflows/verify.yml` only tests `apps.projects`, skipping all 7 other Django apps (`intelligence`, `campaigns`, `telemetry`, `lab`, `ml_models`, `accounts`, `users`).
   - Approved regression `pytest` scripts execute unsandboxed on the host OS.

### Most Important Technical Blockers

1. **P0 Security & Integrity Defects**: Writable `CompanyProfileSerializer.status` (`V03`), unverified duplicate-email password set in `RegisterView.post` (`V01`), missing `verify_artifact_integrity` in `AnomalyDetector.assess` (`P26`/`V21`), and un-sandboxed host `pytest` execution (`A21`/`V08`).
2. **P0/P1 Broken UI & CLI Wiring**: Missing `'Content-Type': 'application/json'` in `AnomalyWorkspace`, `ModelRegistryWorkspace`, and `NoirLabWorkspace` (`T09`/`T17`/`T18`/`T21`/`T24`/`M27`/`E21`); `CampaignCreateSerializer` dropping `execution_mode`/`adaptive_policy`/`pinned_model` (`L01`/`L21`/`S06`); `noir model list` shared `--capability` bug (`S15`); and `noir test`/`run` missing `'status'` (`S02`/`S31`).
3. **CI Blind Spot**: `.github/workflows/verify.yml` omits `apps.intelligence`, `apps.campaigns`, `apps.telemetry`, `apps.lab`, and `apps.ml_models` (`W29`).
4. **Sim-to-Real Training & Evaluation Gap**: Training `Noir-Predict`/`Noir-Detect` on real `TelemetryDatasetExport`s, fixing `NoirDetectTrainer`'s missing independent `test` split evaluation (`E12`/`O15`), and fixing `coordinator.py` feature skew (`N19`).
5. **Missing Core AI Capabilities**: Absent `Noir-Diagnose` (`F01`–`F19`), absent `Noir-Plan` ML planner (`G01`), absent `Noir-Learn` continuous learning loop (`Q18`–`Q25`), and missing frontend UI for `Breakpoint`, `Drift Monitoring`, `Model Compare`, and `Rollback` (`T15`, `T22`–`T24`).

---

## Section 2 — Complete Feature Status Matrix

| ID | Category | Feature | Implementation status | Verification status | Maturity | Intelligence type | Evidence |
|---|---|---|---|---|---|---|---|
| A01 | A | AI-powered regression test generation from failed fault experiments | PARTIAL | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/regression_drafts.py:89-165 (`TestDraftView.post`) |
| A02 | A | Regression generation from individual failed experiment criteria | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/projects/regression_drafts.py:114-127 (`TestDraftView.post`) |
| A03 | A | Automatic extraction of experiment hypotheses, expected behavior and actual behavior | PARTIAL | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/regression_drafts.py:128-149 (`TestDraftView.post`) |
| A04 | A | Evidence-grounded generation using experiment logs and observations | PARTIAL | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/regression_drafts.py:130-149 |
| A05 | A | Structured regression test drafts containing setup, actions and assertions | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/projects/regression_drafts.py:18-36 (`DraftContent`) |
| A06 | A | Evidence references attached to generated drafts | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/projects/regression_drafts.py:26-36 (`DraftContent.validate`) |
| A07 | A | Open questions and uncertainties included in generated drafts | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/projects/regression_drafts.py:23,35 |
| A08 | A | Schema validation of generated AI output | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/projects/regression_drafts.py:18-36 (`DraftContent`) |
| A09 | A | Editable regression test drafts in the frontend | PRESENT | STATIC_VERIFIED | L3 | Conventional software automation | frontend/src/components/RegressionDraftReview.tsx:48-156 (`CriterionEditor`) |
| A10 | A | Human approval workflow for generated tests | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/projects/regression_execution.py:99-124 (`RegressionPilotView.post`) |
| A11 | A | Regression draft rejection and regeneration | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/projects/regression_drafts.py:89-165 (`TestDraftView` has only `get`, `post`, `patch`; `post` returns existing draft if present) |
| A12 | A | Regression draft versioning and revision history | PARTIAL | VERIFIED_TESTS | L2 | Conventional software automation | backend/apps/projects/models.py:220-245 (`RegressionTestDraft.revision`, `ApprovedRegressionTest`) |
| A13 | A | Conversion of approved drafts into executable test code | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/projects/regression_execution.py:16-43 (`Mapping`, `render`) |
| A14 | A | Storage and retrieval of generated regression tests | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/projects/models.py:220-245 |
| A15 | A | CLI execution of approved regression tests | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | cli/cmd/regression.go:195-295 |
| A16 | A | Deterministic assertions independent of LLM judgments | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/projects/regression_execution.py:33-42 (`render`) |
| A17 | A | Automatic verification of generated regression tests | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/projects/regression_execution.py:99-124 (`RegressionPilotView.post` only saves `ApprovedRegressionTest`) |
| A18 | A | Linking regression execution results to originating fault experiments | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/projects/models.py:220-254 |
| A19 | A | Regression test generation from natural-language acceptance criteria | PARTIAL | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/requirements.py:1-140 (`RequirementList`, `RequirementDetail`, `RequirementDrafts`) |
| A20 | A | Regression test lifecycle management | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/projects/regression_drafts.py:89-199 |
| A21 | A | Safe execution and sandboxing of generated code | PARTIAL | VERIFIED_TESTS | L2 | Conventional software automation | backend/apps/projects/regression_execution.py:16-42 (`Mapping`, `render`) |
| B01 | B | AI-powered analysis of fault experiment results | PARTIAL | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/chaos_reporting.py:1-1683 (`generate_experiment_report`) |
| B02 | B | AI analysis of failed regression runs | PARTIAL | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/loop_review.py:23-56 (`LoopReview`) |
| B03 | B | Automated analysis of execution logs | PARTIAL | VERIFIED_TESTS | L2 | Conventional software automation | backend/apps/projects/case_history.py:29-70,105-118 (`parse_report`, `FailureGroups`) |
| B04 | B | Identification of abnormal observed behavior | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/projects/chaos_reporting.py:329-715 (`FindingDetector`) |
| B05 | B | Generation of possible failure causes | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/chaos_reporting.py:717-779 (`RootCauseIndicator.infer_root_causes`) |
| B06 | B | Explicit uncertainty reporting | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/intelligence/reporting.py:42-135 |
| B07 | B | Recommended diagnostic checks | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/intelligence/reporting.py:70-115 |
| B08 | B | Evidence-grounded explanations rather than unsupported conclusions | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/intelligence/reporting.py:16-146 |
| B09 | B | Structured AI run review generation | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/intelligence/controller.py:140-239 |
| B10 | B | Persistent storage of AI reviews | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/intelligence/models.py:9-94 (`ExecutionDecision`) |
| B11 | B | AI review history in the CLI | PARTIAL | VERIFIED_TESTS | L2 | Conventional software automation | cli/cmd/regression.go:175-182 |
| B12 | B | AI review history in the frontend | PRESENT | STATIC_VERIFIED | L3 | Conventional software automation | frontend/src/components/IntelligenceStatusPanel.tsx:1-144 |
| B13 | B | Run ID and experiment ID traceability | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/intelligence/models.py:11-22 |
| B14 | B | Flaky-test detection | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/projects/case_history.py:100-136 (`comparable`, `FlakyCandidates`) |
| B15 | B | AI-assisted flaky-test triage | PARTIAL | VERIFIED_TESTS | L2 | Deterministic rule-based intelligence | backend/apps/projects/case_history.py:133-136 (`FlakyCandidates.post`) |
| B16 | B | Distinction between infrastructure failures and application failures | PARTIAL | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/intelligence/policies.py:72-90 (`NoirPolicyEngine.evaluate`) |
| B17 | B | Failure categorization | PARTIAL | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/chaos_reporting.py:329-715 |
| B18 | B | Automated root-cause investigation | PARTIAL | VERIFIED_TESTS | L2 | Deterministic rule-based intelligence | backend/apps/projects/chaos_reporting.py:717-779 (`RootCauseIndicator`) |
| B19 | B | Correlation between telemetry, fault configuration and failure | PARTIAL | VERIFIED_TESTS | L3 | Hybrid (rule-based + ML) | backend/apps/projects/chaos_reporting.py:395-450 |
| B20 | B | Automated reliability report generation | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/projects/chaos_reporting.py:898-1683 |
| B21 | B | Actionable reliability improvement recommendations | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/chaos_reporting.py:782-895 (`RecommendationEngine`) |
| C01 | C | AI-assisted regression execution loop | PARTIAL | VERIFIED_TESTS | L3 | Hybrid (deterministic policy + ML in campaigns) | cli/cmd/regression.go:100-190,390-453 |
| C02 | C | Repeated execution of approved regression tests | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | cli/cmd/regression.go:115-185 |
| C03 | C | Automatic repeat-or-stop decisions | PRESENT | VERIFIED_TESTS | L4 | Hybrid (deterministic policy + ML/statistical arbiter) | backend/apps/intelligence/policies.py:16-166 (`NoirPolicyEngine`) |
| C04 | C | Minimum observation requirements | PARTIAL | VERIFIED_TESTS | L3 | Statistical prediction | backend/apps/ml_models/models.py:194 (`min_attempts_before_early_stop`) |
| C05 | C | Configurable maximum attempt limits | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | cli/cmd/regression.go:390-396 |
| C06 | C | Immediate stop on assertion failure | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/intelligence/policies.py:85-92 |
| C07 | C | Immediate stop on execution error | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/intelligence/policies.py:72-84 |
| C08 | C | Continue testing when failure risk is elevated | PARTIAL | VERIFIED_TESTS | L3 | Hybrid (ML + statistical + rule-based) | backend/apps/ml_models/adaptive_engine.py:92-158 |
| C09 | C | Continue testing when observations are insufficient | PRESENT | VERIFIED_TESTS | L4 | Hybrid (rule-based + statistical) | backend/apps/ml_models/adaptive_engine.py:72-144 |
| C10 | C | Stop testing when risk is sufficiently low | PARTIAL | VERIFIED_TESTS | L3 | Hybrid (ML + statistical) | backend/apps/ml_models/adaptive_engine.py:72-174 |
| C11 | C | Structured decision explanations | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/intelligence/reporting.py:16-146 |
| C12 | C | Execution decision history | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/intelligence/models.py:9-94 |
| C13 | C | Deterministic policy-based execution | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/intelligence/policies.py:16-166 |
| C14 | C | ML-assisted execution decisions | PARTIAL | VERIFIED_TESTS | L3 | Hybrid (Classical ML + deterministic safety) | backend/apps/ml_models/adaptive_engine.py:115-174 |
| C15 | C | Rule-based fallback when ML inference is unavailable | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/intelligence/controller.py:124-160 |
| C16 | C | Human-configurable execution policy | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/ml_models/views.py:328-350 (`AdaptivePoliciesView.post`) |
| C17 | C | Execution budget enforcement | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/intelligence/policies.py:54-60 |
| C18 | C | Integration with the Go CLI | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | cli/cmd/regression.go:100-300 |
| C19 | C | Integration with the backend | PRESENT | VERIFIED_TESTS | L4 | Hybrid (deterministic + ML) | backend/apps/projects/loop_review.py:23-56 |
| C20 | C | Visualization of repeated execution results | PARTIAL | STATIC_VERIFIED | L3 | Conventional software automation | frontend/src/components/CampaignWorkspace.tsx:480-662 |
| D01 | D | A genuine custom failure prediction model | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:1-515 (`NoirPredictTrainer`, `NoirPredictVectorizer`, `NoirPredictPredictor`) |
| D02 | D | Prediction of the probability that the next execution will fail | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:183,468-505 |
| D03 | D | Logistic regression or another implemented ML algorithm | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:9,196,227-236 |
| D04 | D | Historical execution outcome features | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:27-39 |
| D05 | D | Execution duration features | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:31-45 |
| D06 | D | Retry history features | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/predict_pipeline.py:26-51 (`NUMERIC_FEATURES` has 19 entries, no retry feature) |
| D07 | D | Fault configuration features | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:39,49 |
| D08 | D | Environment and telemetry features | PARTIAL | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:26-51 |
| D09 | D | Commit or application version features | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/predict_pipeline.py:26-51 |
| D10 | D | Feature preprocessing | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:58-166 (`NoirPredictVectorizer`) |
| D11 | D | Model training pipeline | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:187-368 (`NoirPredictTrainer`) |
| D12 | D | Model serialization and persistence | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:277-291 |
| D13 | D | Local CPU-based inference | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:371-515 (`NoirPredictPredictor`) |
| D14 | D | Inference API | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/views.py:208-221 (`ModelPredictView`) |
| D15 | D | Integration with the adaptive execution loop | PARTIAL | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/adaptive_engine.py:115-174 |
| D16 | D | Prediction confidence or uncertainty | PARTIAL | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:468-505 |
| D17 | D | Probability calibration | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/calibration.py:1-65 (`PlattCalibrator`) |
| D18 | D | Brier score evaluation | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/ml_models/baselines.py:66 (`brier_score_loss`) |
| D19 | D | Comparison against a rule-based prediction baseline | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/ml_models/baselines.py:84-164 |
| D20 | D | Independent training and testing datasets | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/lab/dataset_builder.py:79-118 (`LabDatasetBuilder.build_dataset`) |
| D21 | D | Handling of class imbalance | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/predict_pipeline.py:228 (`LogisticRegression(C=float(c_val), max_iter=1000, random_state=42)`) |
| D22 | D | Handling of insufficient data | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:209-217 (`NoirPredictTrainingError`) |
| D23 | D | Handling of censored observations | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/lab/runner.py:364,379-388 |
| D24 | D | Prevention of training data leakage | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/telemetry/features.py:41-44,84 |
| D25 | D | Model validation and promotion gates | PARTIAL | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:294-303 |
| D26 | D | Prediction history and auditability | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/models.py:100-148 (`ShadowPredictionRecord`), 210-250 (`AdaptiveDecisionRecord`) |
| D27 | D | Fallback when prediction quality is insufficient | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/ml_models/predict_pipeline.py:418-467 |
| E01 | E | A genuine custom anomaly detection model | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/detect_pipeline.py:1-437 (`NoirDetectTrainer`, `AnomalyDetector`) |
| E02 | E | Automated anomaly baseline generation | PRESENT | VERIFIED_TESTS | L4 | Statistical prediction | backend/apps/ml_models/detect_pipeline.py:88-132 |
| E03 | E | Detection of abnormal execution duration | PARTIAL | VERIFIED_TESTS | L3 | Hybrid (Classical ML + statistical) | backend/apps/ml_models/detect_pipeline.py:22-29 (`ANOMALY_FEATURE_KEYS`) |
| E04 | E | Detection of abnormal error rates | PRESENT | VERIFIED_TESTS | L4 | Hybrid (Classical ML + statistical) | backend/apps/ml_models/detect_pipeline.py:23-24,156-162,285-315 |
| E05 | E | Detection of abnormal dependency behavior | PARTIAL | VERIFIED_TESTS | L2 | Hybrid (Classical ML + statistical) | backend/apps/ml_models/detect_pipeline.py:22-29 |
| E06 | E | Detection of abnormal resource utilization | PARTIAL | VERIFIED_TESTS | L3 | Hybrid (Classical ML + statistical) | backend/apps/ml_models/detect_pipeline.py:25,316-320,362-366 |
| E07 | E | Detection of abnormal latency | PRESENT | VERIFIED_TESTS | L4 | Hybrid (Classical ML + statistical) | backend/apps/ml_models/detect_pipeline.py:22,26,356-370 |
| E08 | E | Multivariate anomaly detection | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/detect_pipeline.py:22-29,150-177 |
| E09 | E | Anomaly scoring | PRESENT | VERIFIED_TESTS | L4 | Hybrid (Classical ML + statistical) | backend/apps/ml_models/detect_pipeline.py:336-380 |
| E10 | E | Configurable anomaly thresholds | PARTIAL | VERIFIED_TESTS | L3 | Hybrid (Classical ML + statistical) | backend/apps/ml_models/detect_pipeline.py:139,174,307,317,374 |
| E11 | E | Model training | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/detect_pipeline.py:57-249 |
| E12 | E | Model evaluation | PARTIAL | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/detect_pipeline.py:187-240 |
| E13 | E | Recall measurement | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/detect_pipeline.py:189-200 |
| E14 | E | Precision measurement | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/detect_pipeline.py:187-238 (only `threshold_score`, `false_positive_rate`, `detection_recall` stored) |
| E15 | E | False positive rate measurement | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/detect_pipeline.py:187-205 |
| E16 | E | False negative measurement | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/detect_pipeline.py:187-238 |
| E17 | E | Anomaly event generation | PRESENT | VERIFIED_TESTS | L4 | Hybrid (Classical ML + statistical) | backend/apps/ml_models/detect_pipeline.py:390-425 |
| E18 | E | Persistent anomaly history | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/models.py:300-354 |
| E19 | E | CLI anomaly inspection | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | cli/cmd/ml_commands.go:284-307 (`noir anomaly list`) |
| E20 | E | Frontend anomaly visualization | PARTIAL | STATIC_VERIFIED | L2 | Conventional software automation | frontend/src/components/AnomalyWorkspace.tsx:1-132 |
| E21 | E | Anomaly acknowledgement and resolution actions | BROKEN | VERIFIED_TESTS | L2 | Conventional software automation | backend/apps/ml_models/views.py:441-456 (`AnomalyEventActionView`) |
| E22 | E | Champion model deployment | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/registry.py:37-77 (`transition_model_state`) |
| E23 | E | Live inference integration | PARTIAL | VERIFIED_TESTS | L3 | Hybrid (Classical ML + statistical) | backend/apps/campaigns/coordinator.py:871-881,909 |
| E24 | E | Anomaly explanations | PRESENT | VERIFIED_TESTS | L3 | Hybrid (Classical ML + statistical) | backend/apps/ml_models/detect_pipeline.py:382-388 |
| E25 | E | Integration with autonomous investigation | PARTIAL | VERIFIED_TESTS | L2 | Hybrid (ML + deterministic) | backend/apps/ml_models/adaptive_engine.py:130,150-152 |
| F01 | F | Dedicated Noir-Diagnose model or equivalent functionality | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/intelligence/contracts.py:17 (`NOIR_DIAGNOSE = 'Noir-Diagnose'`)  |
| F02 | F | Failure classification training data | PARTIAL | VERIFIED_TESTS | L2 | Supporting ML infrastructure | backend/apps/lab/models.py:39 (`LabExperimentRun.failure_class`) |
| F03 | F | ML-based failure classification | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/ (contains only `predict_pipeline.py` and `detect_pipeline.py`) |
| F04 | F | Prediction of likely failure categories | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/models.py:23-25 |
| F05 | F | Database failure diagnosis | PARTIAL | VERIFIED_TESTS | L2 | Deterministic rule-based intelligence | noir-lab/scenarios/library.py:8-22 (`db_connection_interruption`) |
| F06 | F | Network failure diagnosis | PARTIAL | VERIFIED_TESTS | L2 | Deterministic rule-based intelligence | backend/apps/projects/chaos_reporting.py:395-490,717-779 |
| F07 | F | Resource exhaustion diagnosis | PARTIAL | VERIFIED_TESTS | L2 | Deterministic rule-based intelligence | backend/apps/projects/chaos_reporting.py:490-545,745-755 |
| F08 | F | Application logic failure diagnosis | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/intelligence/reporting.py:76 |
| F09 | F | Dependency failure diagnosis | PARTIAL | VERIFIED_TESTS | L2 | Deterministic rule-based intelligence | backend/apps/projects/chaos_reporting.py:755-765 |
| F10 | F | Configuration-related failure diagnosis | PARTIAL | VERIFIED_TESTS | L2 | Deterministic rule-based intelligence | backend/apps/projects/chaos_reporting.py:350-450,735-745 |
| F11 | F | Multi-fault diagnosis | PARTIAL | VERIFIED_TESTS | L2 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:101-110 |
| F12 | F | Ranking of possible causes | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/projects/chaos_reporting.py:717-779 |
| F13 | F | Confidence and uncertainty reporting | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/chaos_reporting.py:215-327,717-779 |
| F14 | F | Evidence supporting each diagnosis | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/chaos_reporting.py:725-779 |
| F15 | F | Recommended verification experiments | PARTIAL | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/experiment_recommendations.py:113-154 |
| F16 | F | Distinction between correlation and causation | PARTIAL | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/intelligence/reporting.py:42-135,208 |
| F17 | F | Human feedback on diagnostic correctness | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/projects/chaos_reporting.py |
| F18 | F | Diagnosis integration with regression generation | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/projects/regression_drafts.py:114-149 (`TestDraftView.post`) |
| F19 | F | Diagnosis model evaluation | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/ |
| G01 | G | Dedicated Noir-Plan model or equivalent functionality | PARTIAL | VERIFIED_TESTS | L2 | Deterministic rule-based intelligence | backend/apps/intelligence/contracts.py:16 (`NOIR_PLAN = 'Noir-Plan'`)  |
| G02 | G | Recommendation of the next reliability experiment | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/experiment_recommendations.py:113-154 |
| G03 | G | Experiment recommendations based on previous results | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/intelligence/templates.py:310-365 |
| G04 | G | Recommendations based on historical failures | PARTIAL | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/intelligence/templates.py:320-355 |
| G05 | G | Identification of untested fault scenarios | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/intelligence/templates.py:305-345 |
| G06 | G | Reliability coverage gap detection | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/intelligence/templates.py:298-368 |
| G07 | G | Risk-based experiment prioritization | PARTIAL | VERIFIED_TESTS | L2 | Deterministic rule-based intelligence | backend/apps/intelligence/templates.py:335-365 |
| G08 | G | Selection of fault types | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/intelligence/templates.py:298-368 |
| G09 | G | Selection of fault intensity | PARTIAL | VERIFIED_TESTS | L3 | Hybrid (rule-based + numerical search) | backend/apps/intelligence/templates.py:275-296 (`_default_parameters`) |
| G10 | G | Selection of fault duration | PARTIAL | VERIFIED_TESTS | L2 | Deterministic rule-based intelligence | backend/apps/intelligence/templates.py:348 (`duration=15`) |
| G11 | G | Selection of affected services or dependencies | PARTIAL | VERIFIED_TESTS | L2 | Deterministic rule-based intelligence | backend/apps/projects/experiment_recommendations.py:120-135 |
| G12 | G | Selection of combined fault scenarios | PARTIAL | VERIFIED_TESTS | L2 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:45-110 |
| G13 | G | Experiment cost estimation | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/projects/experiment_recommendations.py |
| G14 | G | Experiment budget enforcement | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/campaigns/budget.py:28-176 |
| G15 | G | Recommendation explanations | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/intelligence/templates.py:345-365 |
| G16 | G | Safety-aware experiment planning | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/campaigns/safety.py:25-219 (`CampaignSafetyEngine`) |
| G17 | G | Automatic experiment sequencing | PARTIAL | VERIFIED_TESTS | L3 | Hybrid (rule-based + numerical search) | backend/apps/campaigns/strategies.py:9-164 |
| G18 | G | Adaptation of plans to newly observed results | PARTIAL | VERIFIED_TESTS | L3 | Hybrid (numerical search + ML/statistical early stop) | noir-lab/breakpoint_campaign.py:79-100 |
| H01 | H | Test recommendation based on Git changes | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | cli/cmd/recommend.go:31-73 |
| H02 | H | Pull request-based test selection | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/models.py:125-142 (`PullRequestTestSelection`) |
| H03 | H | Git commit analysis | PARTIAL | STATIC_VERIFIED | L2 | Conventional software automation | cli/cmd/recommend.go:42-60 |
| H04 | H | Changed file analysis | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/projects/pr_selection.py:22-58,120-155 |
| H05 | H | Mapping between source code and regression tests | PARTIAL | VERIFIED_TESTS | L2 | Conventional software automation | cli/cmd/recommend.go:35-40 (`noir.test-map.json`) |
| H06 | H | Automatic test inventory discovery | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | cli/internal/detector/test_detector.go:1-407 (`FindTestFiles`) |
| H07 | H | Historical failure-based test selection | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/pr_selection.py:125-145 |
| H08 | H | Dependency-aware test selection | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/projects/pr_selection.py:120-160 |
| H09 | H | Risk-based test prioritization | PARTIAL | VERIFIED_TESTS | L2 | Deterministic rule-based intelligence | backend/apps/projects/pr_selection.py:135-145 |
| H10 | H | Ranking of recommended regression tests | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/pr_selection.py:135-145 |
| H11 | H | Explanation of each recommendation | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/pr_selection.py:148-165 |
| H12 | H | Execution of recommended test subsets | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | cli/cmd/recommend.go:65-73 (`fmt.Println(string(b))`) |
| H13 | H | Measurement of test selection effectiveness | PRESENT | VERIFIED_TESTS | L3 | Statistical prediction | backend/apps/projects/pr_selection.py:60-103 (`selection_payload`) |
| H14 | H | Integration with Git repositories | PARTIAL | STATIC_VERIFIED | L2 | Conventional software automation | cli/cmd/recommend.go:42-60 |
| H15 | H | Integration with pull request workflows | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | .github/workflows/verify.yml:1-30 (does not call `noir recommend`) |
| H16 | H | CI/CD integration for recommended tests | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | .github/workflows/verify.yml:1-30 |
| I01 | I | Configurable adaptive execution engine | PRESENT | VERIFIED_TESTS | L3 | Hybrid (ML + statistical + rule-based) | backend/apps/ml_models/adaptive_engine.py:15-212 |
| I02 | I | Rule-based risk estimation | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/ml_models/baselines.py:114-141 (`RuleBasedBaseline`) |
| I03 | I | ML-based risk estimation | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/adaptive_engine.py:115-153 |
| I04 | I | Hybrid rule-based and ML decision-making | PRESENT | VERIFIED_TESTS | L4 | Hybrid (ML + rule-based) | backend/apps/ml_models/adaptive_engine.py:43-174 |
| I05 | I | Dynamic stopping conditions | PRESENT | VERIFIED_TESTS | L3 | Hybrid (ML + statistical + rule-based) | backend/apps/ml_models/adaptive_engine.py:43-174 |
| I06 | I | Adaptive attempt allocation | PARTIAL | VERIFIED_TESTS | L2 | Hybrid (ML + statistical) | backend/apps/ml_models/adaptive_engine.py:92-174 |
| I07 | I | Confidence-aware stopping | PRESENT | VERIFIED_TESTS | L3 | Statistical prediction | backend/apps/ml_models/statistical_evidence.py:34-114 (`evaluate_statistical_evidence`) |
| I08 | I | Failure-aware stopping | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/ml_models/adaptive_engine.py:54-59 |
| I09 | I | Execution cost reduction | PRESENT | VERIFIED_TESTS | L3 | Hybrid (ML + statistical) | backend/apps/ml_models/simulator.py:13-128 |
| I10 | I | Policy simulation | PRESENT | VERIFIED_TESTS | L4 | Hybrid (ML + statistical) | backend/apps/ml_models/simulator.py:13-128 |
| I11 | I | Policy inspection | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/ml_models/views.py:271-326 (`AdaptivePoliciesView.get`) |
| I12 | I | Comparison with fixed-attempt execution | PRESENT | VERIFIED_TESTS | L4 | Statistical prediction | backend/apps/ml_models/simulator.py:92-108 |
| I13 | I | Measurement of saved execution attempts | PRESENT | VERIFIED_TESTS | L4 | Statistical prediction | backend/apps/ml_models/models.py:253-276 (`AdaptiveSimulationResult`) |
| I14 | I | Measurement of missed failures | PRESENT | VERIFIED_TESTS | L4 | Statistical prediction | backend/apps/ml_models/simulator.py:86-107 |
| I15 | I | False early-stop analysis | PARTIAL | VERIFIED_TESTS | L3 | Statistical prediction | backend/apps/ml_models/models.py:265 |
| I16 | I | Policy configuration persistence | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/models.py:175-207 (`AdaptivePolicy`) |
| I17 | I | Policy versioning | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/models.py:175-207 (`AdaptivePolicy` has only `created_at`/`updated_at`, no `version`) |
| I18 | I | Decision reproducibility | PARTIAL | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/intelligence/models.py:29-31 (`observation_contract`, `prediction_contract` persisted) |
| I19 | I | Safe fallback behavior | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/ml_models/adaptive_engine.py:43-174 |
| I20 | I | Production policy enforcement | PARTIAL | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/campaigns/safety.py:47-63 |
| J01 | J | Dedicated Noir-Explore component or equivalent functionality | PARTIAL | VERIFIED_RUNTIME | L2 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:1-125 (`run_campaign`) |
| J02 | J | Automatic identification of system breaking points | PARTIAL | VERIFIED_RUNTIME | L2 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:79-111 |
| J03 | J | Fault intensity exploration | PARTIAL | VERIFIED_RUNTIME | L2 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:12-21,66-99 |
| J04 | J | Network-delay exploration | PRESENT | VERIFIED_RUNTIME | L2 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:48-99 |
| J05 | J | CPU pressure exploration | PARTIAL | VERIFIED_RUNTIME | L2 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:16,52,66 |
| J06 | J | Memory pressure exploration | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | noir-lab/breakpoint_campaign.py:11-21 (only `variant`, `limit_ms`, `workers`, `max_delay_ms`, `seed`) |
| J07 | J | Dependency failure exploration | PARTIAL | VERIFIED_RUNTIME | L2 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:28-30 (`app._simulate_dependency('db', simulated_workers=cpu)`) |
| J08 | J | Numerical prediction of the next experiment setting | PRESENT | VERIFIED_RUNTIME | L2 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:79-99 |
| J09 | J | Linear interpolation or regression-based breakpoint estimation | PRESENT | VERIFIED_RUNTIME | L2 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:81-94 |
| J10 | J | Endpoint bracketing | PRESENT | VERIFIED_RUNTIME | L3 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:66-77 |
| J11 | J | Midpoint or binary-search fallback | PRESENT | VERIFIED_RUNTIME | L3 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:86-93 |
| J12 | J | Adaptive search-space refinement | PRESENT | VERIFIED_RUNTIME | L3 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:93-99 |
| J13 | J | Identification of adjacent passing and failing settings | PRESENT | VERIFIED_RUNTIME | L3 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:79,105-110 |
| J14 | J | Configurable latency or reliability thresholds | PARTIAL | VERIFIED_RUNTIME | L2 | Conventional software automation | noir-lab/breakpoint_campaign.py:13,32-33 |
| J15 | J | Configurable search resolution | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | noir-lab/breakpoint_campaign.py:17,79,84,94 (`% 10`, `> 10`, `// 10`, `* 10`) |
| J16 | J | Baseline validation before fault injection | PRESENT | VERIFIED_RUNTIME | L3 | Deterministic rule-based intelligence | noir-lab/breakpoint_campaign.py:45-47 |
| J17 | J | Recovery validation after fault removal | PRESENT | VERIFIED_RUNTIME | L3 | Deterministic rule-based intelligence | noir-lab/breakpoint_campaign.py:53-57 |
| J18 | J | Repeated trials using controlled seeds | PRESENT | VERIFIED_RUNTIME | L3 | Conventional software automation | noir-lab/breakpoint_campaign.py:35-63 (`for trial in range(2)`, `seed + trial`) |
| J19 | J | Detection of inconsistent trial results | PRESENT | VERIFIED_RUNTIME | L3 | Deterministic rule-based intelligence | noir-lab/breakpoint_campaign.py:39,59-62 (`if len(set(verdicts)) > 1`) |
| J20 | J | Inconclusive result handling | PRESENT | VERIFIED_RUNTIME | L3 | Deterministic rule-based intelligence | noir-lab/breakpoint_campaign.py:60-62 |
| J21 | J | Early stopping when the baseline fails | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | noir-lab/breakpoint_campaign.py:45-47 |
| J22 | J | Early stopping when recovery fails | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | noir-lab/breakpoint_campaign.py:56-57 |
| J23 | J | No-failure-observed result handling | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | noir-lab/breakpoint_campaign.py:71-77 |
| J24 | J | Detailed evidence for each selected experiment | PRESENT | VERIFIED_RUNTIME | L3 | Conventional software automation | noir-lab/breakpoint_campaign.py:35-65 |
| J25 | J | Explanation of why the next fault setting was selected | PRESENT | VERIFIED_RUNTIME | L3 | Deterministic rule-based intelligence | noir-lab/breakpoint_campaign.py:67,72,88,92,102 |
| J26 | J | Search termination and bounded experiment counts | PRESENT | VERIFIED_RUNTIME | L3 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:79,93-95 |
| J27 | J | Standalone breakpoint campaign runner | PRESENT | VERIFIED_RUNTIME | L3 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:1-125 |
| J28 | J | Breakpoint campaign CLI command | PARTIAL | STATIC_VERIFIED | L2 | Conventional software automation | cli/cmd/lab.go:205-238 |
| J29 | J | Breakpoint campaign backend API | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/lab/views.py:31-63 (`LabBreakpointView`) |
| J30 | J | Storage of breakpoint reports in project test-run history | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/lab/views.py:50-63 |
| J31 | J | Breakpoint report visualization | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | frontend/src/components/NoirLabWorkspace.tsx:1-226 |
| J32 | J | Detection or handling of non-monotonic system behavior | PARTIAL | STATIC_VERIFIED | L1 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:59-62,86-93 |
| J33 | J | Integration with real deployed applications | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | noir-lab/breakpoint_campaign.py:28-57 |
| J34 | J | Integration with real infrastructure metrics | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | noir-lab/applications/shop_service.py:138-210 (`latency_ms = delay_ms`) |
| J35 | J | Traffic-window and percentile-based latency measurements | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | noir-lab/breakpoint_campaign.py:28-65,81 |
| J36 | J | Multidimensional breakpoint exploration | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | noir-lab/breakpoint_campaign.py:11-21,66-110 |
| K01 | K | Simultaneous injection of multiple faults | PARTIAL | VERIFIED_RUNTIME | L2 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:50-53 |
| K02 | K | Network and CPU fault combination | PRESENT | VERIFIED_RUNTIME | L2 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:50-53 |
| K03 | K | Individual fault control experiments | PRESENT | VERIFIED_RUNTIME | L3 | Deterministic rule-based intelligence | noir-lab/breakpoint_campaign.py:51,66,102 |
| K04 | K | Combined fault control experiments | PRESENT | VERIFIED_RUNTIME | L3 | Deterministic rule-based intelligence | noir-lab/breakpoint_campaign.py:52,66-70 |
| K05 | K | Verification that individual faults pass independently | PRESENT | VERIFIED_RUNTIME | L3 | Deterministic rule-based intelligence | noir-lab/breakpoint_campaign.py:66-70,101-109 |
| K06 | K | Detection of failures caused by overlapping faults | PRESENT | VERIFIED_RUNTIME | L3 | Deterministic rule-based intelligence | noir-lab/breakpoint_campaign.py:50-53,101-110 |
| K07 | K | Combination attribution | PRESENT | VERIFIED_RUNTIME | L3 | Deterministic rule-based intelligence | noir-lab/breakpoint_campaign.py:101-109 |
| K08 | K | Evidence for `requires_combination_in_trials` | PRESENT | VERIFIED_RUNTIME | L3 | Conventional software automation | noir-lab/breakpoint_campaign.py:66-110 |
| K09 | K | Controlled fault removal | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | noir-lab/breakpoint_campaign.py:53-55 |
| K10 | K | Recovery verification | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | noir-lab/breakpoint_campaign.py:56-57 |
| K11 | K | Sequential fault combinations | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | noir-lab/breakpoint_campaign.py:42-58 |
| K12 | K | Exploration of more than two fault dimensions | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | noir-lab/breakpoint_campaign.py:11-55 |
| K13 | K | Automatic identification of relevant fault combinations | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/projects/chaos_reporting.py:886,890 (static text strings only) |
| K14 | K | Fault interaction analysis | PARTIAL | VERIFIED_RUNTIME | L2 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:101-110 |
| K15 | K | Reproducibility of combined fault failures | PRESENT | VERIFIED_RUNTIME | L3 | Conventional software automation | noir-lab/breakpoint_campaign.py:35-63 |
| K16 | K | Regression generation from combined fault failures | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/lab/views.py:50-63 |
| K17 | K | Combined fault exploration against real applications | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/campaigns/safety.py:194-217 |
| L01 | L | Autonomous campaign creation | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/campaigns/views.py:36-83 |
| L02 | L | Campaign execution engine | PRESENT | VERIFIED_TESTS | L4 | Autonomous orchestration | backend/apps/campaigns/coordinator.py:53-1118 (`CampaignOrchestrator`) |
| L03 | L | Sequential experiment execution | PRESENT | VERIFIED_TESTS | L4 | Autonomous orchestration | backend/apps/campaigns/strategies.py:9-95 |
| L04 | L | Adaptive selection of subsequent experiments | PARTIAL | VERIFIED_TESTS | L2 | Hybrid (ML + rule-based) | backend/apps/campaigns/coordinator.py:883-923 |
| L05 | L | Autonomous failure investigation | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/campaigns/coordinator.py:883-935 |
| L06 | L | Autonomous anomaly investigation | PARTIAL | VERIFIED_TESTS | L2 | Hybrid (ML + deterministic) | backend/apps/campaigns/coordinator.py:871-909 |
| L07 | L | Campaign hypothesis generation | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/campaigns/models.py:30-80 |
| L08 | L | Automated hypothesis verification | PARTIAL | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/projects/chaos_reporting.py:191-327 (`HypothesisEvaluator`) |
| L09 | L | Intelligent campaign termination | PRESENT | VERIFIED_TESTS | L3 | Hybrid (ML + statistical + rule-based) | backend/apps/campaigns/coordinator.py:926-970 |
| L10 | L | Fault intensity adjustment during campaigns | PARTIAL | VERIFIED_RUNTIME | L2 | Numerical search and optimization | noir-lab/breakpoint_campaign.py:79-100 |
| L11 | L | Campaign execution budgets | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/campaigns/budget.py:28-176 |
| L12 | L | Campaign safety limits | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/campaigns/safety.py:25-219 |
| L13 | L | Campaign cancellation | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/campaigns/coordinator.py:320-397 |
| L14 | L | Campaign pause and resume | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/campaigns/coordinator.py:259-318 |
| L15 | L | Campaign checkpointing | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/campaigns/coordinator.py:88-179 (`reclaim_expired_leases`) |
| L16 | L | Campaign history | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/campaigns/models.py:30-338 |
| L17 | L | Campaign result persistence | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/campaigns/reporting.py:12-177 |
| L18 | L | Autonomous generation of regression drafts | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/campaigns/coordinator.py |
| L19 | L | Human approval checkpoints | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/projects/regression_execution.py:99-124 |
| L20 | L | Autonomous reliability summaries | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/campaigns/reporting.py:12-177 |
| L21 | L | Campaign integration with Noir-Predict | PARTIAL | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/campaigns/coordinator.py:883-923 |
| L22 | L | Campaign integration with Noir-Detect | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/campaigns/coordinator.py:870-881,909 |
| L23 | L | Campaign integration with Noir-Diagnose | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/campaigns/coordinator.py |
| L24 | L | Campaign integration with Noir-Plan | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/campaigns/strategies.py:1-164 |
| L25 | L | Campaign integration with breakpoint exploration | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | noir-lab/breakpoint_campaign.py |
| L26 | L | End-to-end Inject -> Observe -> Analyze -> Generate -> Verify -> Repeat workflow | PARTIAL | VERIFIED_TESTS | L3 | Autonomous orchestration | backend/apps/projects/views.py (`FaultInjection`) |
| M01 | M | Dedicated Noir Lab environment | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | noir-lab/ |
| M02 | M | Simulated application fixtures | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | noir-lab/applications/shop_service.py:51-280 (`LabApplicationState`, `create_lab_server`) |
| M03 | M | Shop service simulation | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | noir-lab/applications/shop_service.py:1-320 |
| M04 | M | Healthy application variants | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | noir-lab/applications/shop_service.py:17-22 (`healthy_v1`) |
| M05 | M | Intentionally faulty application variants | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | noir-lab/applications/shop_service.py:23-48 (`VARIANT_DEFINITIONS`) |
| M06 | M | Database dependency simulation | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | noir-lab/applications/shop_service.py:55-65,138-210 |
| M07 | M | Network fault simulation | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | noir-lab/scenarios/library.py:34-60 |
| M08 | M | CPU fault simulation | PRESENT | VERIFIED_TESTS | L3 | Supporting ML infrastructure | noir-lab/scenarios/library.py:76-89 (`worker_delayed_processing`) |
| M09 | M | Memory fault simulation | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | noir-lab/scenarios/library.py:62-74 |
| M10 | M | Intermittent failure simulation | PRESENT | VERIFIED_TESTS | L3 | Supporting ML infrastructure | noir-lab/applications/shop_service.py:42-48,175-185 |
| M11 | M | Controlled latency simulation | PRESENT | VERIFIED_RUNTIME | L4 | Supporting ML infrastructure | noir-lab/applications/shop_service.py:138-210 |
| M12 | M | Reproducible experiment seeds | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/lab/runner.py:90-140 |
| M13 | M | Fault scenario catalog | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | noir-lab/scenarios/library.py:5-107 (`SCENARIOS`) |
| M14 | M | Application variant catalog | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | noir-lab/applications/shop_service.py:17-48 (`VARIANT_DEFINITIONS`) |
| M15 | M | Smoke execution profile | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/runner.py:26-31 (`LAB_PROFILES['smoke']`) |
| M16 | M | Development execution profile | PRESENT | VERIFIED_TESTS | L3 | Supporting ML infrastructure | backend/apps/lab/runner.py:32-38 (`LAB_PROFILES['development']`) |
| M17 | M | Larger training execution profiles | PARTIAL | STATIC_VERIFIED | L3 | Supporting ML infrastructure | backend/apps/lab/runner.py:39-46 (`LAB_PROFILES['extended']`) |
| M18 | M | Automated scenario execution | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/lab/runner.py:90-240 (`run_matrix`, `_run_single_attempt`) |
| M19 | M | Experiment matrix generation | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/lab/runner.py:95-124 |
| M20 | M | Ground-truth labels | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/models.py:32-42 |
| M21 | M | Automated training data generation | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/dataset_builder.py:62-210 |
| M22 | M | Integration with model training | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:187-368 |
| M23 | M | Lab experiment history | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/lab/models.py:10-85 |
| M24 | M | Safe fixture cleanup | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/lab/runner.py:175-190 |
| M25 | M | Lab CLI integration | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | cli/cmd/lab.go:12-240 |
| M26 | M | Lab backend API integration | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/lab/urls.py:12-19 |
| M27 | M | Lab frontend integration | BROKEN | STATIC_VERIFIED | L2 | Conventional software automation | frontend/src/components/NoirLabWorkspace.tsx:1-226 |
| M28 | M | Clear distinction between simulated and real measurements | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/lab/runner.py:101-102 |
| N01 | N | Structured telemetry collection | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/telemetry/models.py:12-149 |
| N02 | N | Collection of execution outcomes | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/projects/models.py:77-122 |
| N03 | N | Collection of execution durations | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | cli/internal/telemetry/collector.go:50-75 |
| N04 | N | Collection of fault settings | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/projects/models.py:145-192 |
| N05 | N | Collection of resource metrics | PARTIAL | VERIFIED_TESTS | L3 | Supporting ML infrastructure | cli/internal/telemetry/collector.go:55-96 |
| N06 | N | Collection of dependency metrics | PARTIAL | VERIFIED_TESTS | L2 | Supporting ML infrastructure | backend/apps/telemetry/models.py:114-118 |
| N07 | N | Collection of retry sequences | PARTIAL | VERIFIED_TESTS | L3 | Supporting ML infrastructure | backend/apps/campaigns/models.py:160-175 |
| N08 | N | Collection of application version information | PARTIAL | VERIFIED_TESTS | L3 | Supporting ML infrastructure | backend/apps/projects/models.py:85-95 (`TestRun.commit`, `dirty`) |
| N09 | N | Collection of environment information | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/telemetry/models.py:101,157 |
| N10 | N | Collection of failure labels | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/models.py:32-42 |
| N11 | N | Historical telemetry storage | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/telemetry/models.py:12-239 |
| N12 | N | Automatic dataset building | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/dataset_builder.py:62-210 |
| N13 | N | Dataset export | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/dataset_builder.py:212-253 |
| N14 | N | Dataset versioning | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/models.py:48-85 (`LabDatasetVersion`) |
| N15 | N | Dataset lineage | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/models.py:52-75 |
| N16 | N | Dataset schema validation | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/dataset_builder.py:29-56 |
| N17 | N | Missing-value handling | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/telemetry/contracts.py:1-60 |
| N18 | N | Feature engineering | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/telemetry/features.py:34-159 (`TemporalFeatureExtractor`) |
| N19 | N | Feature consistency between training and inference | PARTIAL | VERIFIED_TESTS | L3 | Supporting ML infrastructure | backend/apps/ml_models/predict_pipeline.py:435-444 (`FEATURE_SCHEMA_MISMATCH`) |
| N20 | N | Dataset leakage detection | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/dataset_builder.py:16-56 |
| N21 | N | Duplicate sample handling | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/telemetry/models.py:55-58 |
| N22 | N | Grouped or chronological dataset splitting | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/dataset_builder.py:79-118 |
| N23 | N | Prevention of run-level and project-level leakage | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/dataset_builder.py:79-118 |
| N24 | N | Class distribution reporting | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/dataset_builder.py:170-185 (`quality_report['class_distribution']`) |
| N25 | N | Dataset quality reporting | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/dataset_builder.py:165-190 |
| N26 | N | Handling of censored observations | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/runner.py:364,379-388 |
| N27 | N | Real-world dataset ingestion | PARTIAL | VERIFIED_TESTS | L3 | Supporting ML infrastructure | backend/apps/telemetry/views.py:43-85,235-274 |
| N28 | N | Separation of synthetic and real datasets | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/models.py:10-85 |
| N29 | N | Privacy-aware telemetry collection | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/telemetry/contracts.py:79-100 (`ALLOWED_ATTRIBUTE_KEYS`) |
| N30 | N | Reproducible dataset construction | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/dataset_builder.py:62-210 |
| O01 | O | Local model training pipeline | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:187-368 |
| O02 | O | Automated feature preparation | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:58-166 |
| O03 | O | Configurable training parameters | PARTIAL | VERIFIED_TESTS | L2 | Classical machine learning | backend/apps/ml_models/views.py:116-143 |
| O04 | O | Algorithm selection | PARTIAL | VERIFIED_TESTS | L2 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:228 |
| O05 | O | Hyperparameter configuration | PARTIAL | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:196,227-236 |
| O06 | O | Reproducible random seeds | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:228 |
| O07 | O | Model evaluation pipeline | PARTIAL | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:240-275 |
| O08 | O | Baseline model comparison | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/ml_models/baselines.py:84-164 |
| O09 | O | Training metric persistence | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/ml_models/models.py:32-41 |
| O10 | O | Evaluation metric persistence | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/ml_models/models.py:35-41,92 |
| O11 | O | Model artifact persistence | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/ml_models/models.py:42-43 |
| O12 | O | Training failure handling | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/ml_models/predict_pipeline.py:54-56,198-217 |
| O13 | O | Insufficient dataset handling | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:209-217 |
| O14 | O | Independent validation datasets | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/lab/dataset_builder.py:92-118 |
| O15 | O | Independent test datasets | PARTIAL | VERIFIED_TESTS | L3 | Supporting ML infrastructure | backend/apps/ml_models/predict_pipeline.py:254-275 |
| O16 | O | Automated model quality gates | PARTIAL | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:294-303 |
| O17 | O | Prevention of invalid model deployment | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/registry.py:13-77 |
| O18 | O | CPU-only training support | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/requirements.txt:12-20 |
| O19 | O | CPU-only inference support | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:468-505 |
| O20 | O | Training reproducibility | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:228 |
| O21 | O | CLI-accessible model training | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | cli/cmd/ml_commands.go:48-81 (`trainCmd`) |
| O22 | O | Training job tracking | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/views.py:116-143 (`ModelTrainView.post`) |
| P01 | P | Central model registry | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/ml_models/models.py:10-80 (`RegisteredModel`) |
| P02 | P | Model family identification | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/ml_models/models.py:27-31 (`capability`, `name`, `version`) |
| P03 | P | Model versioning | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/ml_models/models.py:27-31,62-66 (`unique_model_family_version`) |
| P04 | P | Model metadata | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/ml_models/models.py:27-60 |
| P05 | P | Model artifact storage | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/ml_models/models.py:42-43 |
| P06 | P | Dataset-to-model lineage | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/ml_models/models.py:53 (`dataset_version` FK) |
| P07 | P | Model training configuration history | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/ml_models/models.py:34 (`training_config`) |
| P08 | P | Model performance history | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/ml_models/models.py:35-41,92,163 |
| P09 | P | Candidate model registration | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/ml_models/predict_pipeline.py:292-368 |
| P10 | P | Model validation states | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/ml_models/models.py:11-21 (`LifecycleState`) |
| P11 | P | Model approval | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/registry.py:37-77 |
| P12 | P | Model rejection | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/registry.py:13-24 |
| P13 | P | Shadow-mode evaluation | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/models.py:100-148 (`ShadowPredictionRecord`) |
| P14 | P | Champion model selection | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | backend/apps/ml_models/registry.py:55-64 |
| P15 | P | Challenger model evaluation | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/registry.py:80-150 (`compare_champion_vs_challenger`) |
| P16 | P | Model comparison | PARTIAL | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/registry.py:80-150 (checks `brier_score` and `roc_auc`, which are absent in `Noir-Detect` `test_metrics`) |
| P17 | P | Model promotion | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/registry.py:37-77 |
| P18 | P | Model deployment | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/ml_models/registry.py:55-68 |
| P19 | P | Model deactivation | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/registry.py:13-24,55-64 |
| P20 | P | Model quarantine | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/registry.py:13-24,60-72,175-176 |
| P21 | P | Model rollback | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/registry.py:153-178 (`rollback_to_version`) |
| P22 | P | Model lifecycle audit trail | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/models.py:83-97 (`ModelPromotionEvent`) |
| P23 | P | Model deployment history | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/models.py:45,83-97 |
| P24 | P | Rejection of models that fail validation | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/ml_models/registry.py:17 |
| P25 | P | Atomic model promotion | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/registry.py:35-77,153-178 |
| P26 | P | Model artifact integrity verification | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/artifacts.py:11-20 |
| P27 | P | Safe concurrent deployment behavior | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/ml_models/registry.py:40-44 |
| P28 | P | Project-level model isolation | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/views.py:9-15 (`ProjectScopedView`) |
| P29 | P | Model registry CLI commands | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | cli/cmd/ml_commands.go:17-222 |
| P30 | P | Model registry backend API | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/urls.py:19-28 |
| P31 | P | Model registry frontend interface | BROKEN | STATIC_VERIFIED | L2 | Conventional software automation | frontend/src/components/ModelRegistryWorkspace.tsx:1-290 |
| Q01 | Q | Runtime model inference monitoring | PARTIAL | VERIFIED_TESTS | L3 | Statistical prediction | backend/apps/ml_models/monitoring.py:11-97 (`evaluate_model_monitoring`) |
| Q02 | Q | Model input distribution monitoring | PRESENT | VERIFIED_TESTS | L3 | Statistical prediction | backend/apps/ml_models/monitoring.py:24-56 |
| Q03 | Q | Data drift detection | PRESENT | VERIFIED_TESTS | L3 | Statistical prediction | backend/apps/ml_models/drift.py:1-47 (`compute_psi`, `compute_ks_test`) |
| Q04 | Q | Feature drift detection | PRESENT | VERIFIED_TESTS | L3 | Statistical prediction | backend/apps/ml_models/monitoring.py:31-56 |
| Q05 | Q | Prediction drift detection | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/monitoring.py:11-97 (no check on `[s.calibrated_probability for s in shadows]`) |
| Q06 | Q | Model performance degradation detection | PARTIAL | VERIFIED_TESTS | L3 | Statistical prediction | backend/apps/ml_models/monitoring.py:57-68 |
| Q07 | Q | Calibration degradation detection | PARTIAL | VERIFIED_TESTS | L2 | Statistical prediction | backend/apps/ml_models/monitoring.py:57-68 |
| Q08 | Q | Configurable monitoring thresholds | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/monitoring.py:60-68 |
| Q09 | Q | Drift report generation | PRESENT | VERIFIED_TESTS | L3 | Statistical prediction | backend/apps/ml_models/models.py:151-172 (`ModelDriftReport`) |
| Q10 | Q | Historical monitoring reports | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/ml_models/models.py:151-172 |
| Q11 | Q | Monitoring CLI commands | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | cli/cmd/ml_commands.go:195-221 (`monitorCmd`) |
| Q12 | Q | Monitoring API | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/ml_models/urls.py:26-27 |
| Q13 | Q | Monitoring dashboard | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | frontend/src/components/ModelRegistryWorkspace.tsx:1-290 (zero references to `monitor` or `drift`) |
| Q14 | Q | Drift alert generation | PARTIAL | VERIFIED_TESTS | L2 | Statistical prediction | backend/apps/ml_models/monitoring.py:60-68,87-96 |
| Q15 | Q | Automatic model quarantine after degradation | PARTIAL | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/ml_models/monitoring.py:69-79 |
| Q16 | Q | Safe fallback after model degradation | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/ml_models/predict_pipeline.py:418-433 |
| Q17 | Q | Automatic rollback policy | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/monitoring.py:69-85 |
| Q18 | Q | Scheduled retraining | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/ |
| Q19 | Q | Drift-triggered retraining | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/monitoring.py:69-96 |
| Q20 | Q | Continuous learning from newly completed experiments | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/campaigns/coordinator.py |
| Q21 | Q | Human feedback incorporation | PARTIAL | VERIFIED_TESTS | L2 | Conventional software automation | backend/apps/ml_models/views.py:441-456 (`AnomalyEventActionView`) |
| Q22 | Q | Dataset refresh pipeline | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/lab/dataset_builder.py |
| Q23 | Q | Retraining validation gates | PARTIAL | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:294-303 |
| Q24 | Q | Champion-versus-challenger evaluation before replacement | PARTIAL | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/registry.py:55-64 (`transition_model_state` promotes any `APPROVED`/`SHADOW_DEPLOYED` model to `ACTIVE` without checking `compare_champion_vs_challenger`) |
| Q25 | Q | Dedicated Noir-Learn component or equivalent functionality | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/intelligence/contracts.py:20 (`NOIR_LEARN = 'Noir-Learn'`) |
| Q26 | Q | Protection against uncontrolled self-modification | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/ml_models/registry.py:37-77 |
| R01 | R | Inventory of all external AI providers | PRESENT | VERIFIED_TESTS | L5 | Conventional software automation | backend/requirements.txt:1-23 (no `openai`, `anthropic`, `google-genai`, `groq`, `ollama`) |
| R02 | R | Identification of all external LLM calls | PRESENT | VERIFIED_TESTS | L5 | Conventional software automation | backend/apps/intelligence/tests.py:223 |
| R03 | R | Identification of OpenAI API dependencies | PRESENT | VERIFIED_TESTS | L5 | Conventional software automation | backend/requirements.txt |
| R04 | R | Local replacement for prediction-related LLM decisions | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:1-515 |
| R05 | R | Local replacement for anomaly analysis decisions | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/ml_models/detect_pipeline.py:1-437 |
| R06 | R | Local replacement for diagnostic decisions | PARTIAL | VERIFIED_TESTS | L2 | Deterministic rule-based intelligence | backend/apps/projects/chaos_reporting.py:717-779 |
| R07 | R | Local replacement for experiment planning decisions | PARTIAL | VERIFIED_TESTS | L3 | Hybrid (rule-based + numerical search) | backend/apps/intelligence/templates.py:298-368 |
| R08 | R | Local alternative for regression generation | PARTIAL | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/intelligence/templates.py:19-273 |
| R09 | R | Local alternative for natural-language explanations | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | backend/apps/intelligence/reporting.py:16-214 |
| R10 | R | Offline inference | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:371-515 |
| R11 | R | Offline training | PRESENT | VERIFIED_TESTS | L4 | Classical machine learning | backend/apps/ml_models/predict_pipeline.py:187-368 |
| R12 | R | Offline execution policy | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/intelligence/policies.py:16-166 |
| R13 | R | Functionality without external AI API credentials | PRESENT | VERIFIED_TESTS | L5 | Conventional software automation | docs/testing-ai-phases.md:3 |
| R14 | R | Functionality without network connectivity | PARTIAL | VERIFIED_TESTS | L4 | Conventional software automation | cli/internal/config/config.go:20 (`https://api.amalskumar.dev`) |
| R15 | R | Optional provider abstraction | PARTIAL | STATIC_VERIFIED | L2 | Conventional software automation | backend/apps/intelligence/interfaces.py:1-140 |
| R16 | R | Graceful external provider failure handling | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/intelligence/controller.py:124-160 |
| R17 | R | Clear separation between locally powered and externally powered features | PRESENT | VERIFIED_TESTS | L5 | Conventional software automation | docs/phase-7-intelligence-architecture.md:1-26 |
| R18 | R | Verification of whether Noir is genuinely independent of external AI services | PRESENT | VERIFIED_TESTS | L5 | Conventional software automation | backend/requirements.txt |
| S01 | S | CLI command: `noir sync` | PRESENT | STATIC_VERIFIED | L3 | Conventional software automation | cli/cmd/sync.go:19-112 |
| S02 | S | CLI command: `noir test` | PARTIAL | STATIC_VERIFIED | L2 | Conventional software automation | cli/cmd/test.go:19-123 |
| S03 | S | CLI command: `noir regression` | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | cli/cmd/regression.go:27-459 |
| S04 | S | CLI command: `noir regression --ai-loop` | PARTIAL | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | cli/cmd/regression.go:100-190,390-453 |
| S05 | S | CLI command: `noir recommend` | PRESENT | STATIC_VERIFIED | L3 | Deterministic rule-based intelligence | cli/cmd/recommend.go:17-73 |
| S06 | S | CLI command: `noir campaign` | PARTIAL | VERIFIED_TESTS | L3 | Autonomous orchestration | cli/cmd/campaign.go:35-475 |
| S07 | S | CLI command: `noir policy inspect` | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | cli/cmd/ml_commands.go:262-278 |
| S08 | S | CLI command: `noir policy simulate` | PRESENT | VERIFIED_TESTS | L3 | Hybrid (ML + statistical) | cli/cmd/ml_commands.go:233-260 |
| S09 | S | CLI command: `noir lab scenarios` | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | cli/cmd/lab.go:20-53 |
| S10 | S | CLI command: `noir lab run` | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | cli/cmd/lab.go:57-96 |
| S11 | S | CLI command: `noir lab breakpoint` | PARTIAL | VERIFIED_RUNTIME | L2 | Numerical search and optimization | cli/cmd/lab.go:205-238 |
| S12 | S | CLI command: `noir lab dataset build` | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | cli/cmd/lab.go:105-137 |
| S13 | S | CLI command: `noir lab dataset export` | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | cli/cmd/lab.go:160-183 |
| S14 | S | CLI command: `noir model train` | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | cli/cmd/ml_commands.go:48-81 |
| S15 | S | CLI command: `noir model list` | BROKEN | STATIC_VERIFIED | L2 | Conventional software automation | cli/cmd/ml_commands.go:23,25-46,79,192 (shared `capability` var overwritten in `init()`) |
| S16 | S | CLI command: `noir model inspect` | PRESENT | STATIC_VERIFIED | L3 | Conventional software automation | cli/cmd/ml_commands.go:83-100 |
| S17 | S | CLI command: `noir model approve` | PRESENT | STATIC_VERIFIED | L3 | Conventional software automation | cli/cmd/ml_commands.go:102-132 |
| S18 | S | CLI command: `noir model shadow` | PRESENT | STATIC_VERIFIED | L3 | Conventional software automation | cli/cmd/ml_commands.go:102-132 |
| S19 | S | CLI command: `noir model deploy` | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | cli/cmd/ml_commands.go:102-132 |
| S20 | S | CLI command: `noir model monitor` | PRESENT | VERIFIED_TESTS | L3 | Statistical prediction | cli/cmd/ml_commands.go:195-221 |
| S21 | S | CLI command: `noir model compare` | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | cli/cmd/ml_commands.go:134-162 |
| S22 | S | CLI command: `noir model quarantine` | PRESENT | STATIC_VERIFIED | L3 | Conventional software automation | cli/cmd/ml_commands.go:102-132 |
| S23 | S | CLI command: `noir model rollback` | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | cli/cmd/ml_commands.go:164-193 |
| S24 | S | CLI command: `noir anomaly list` | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | cli/cmd/ml_commands.go:290-307 |
| S25 | S | CLI command: `noir anomaly action` | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | cli/cmd/ml_commands.go:309-334 |
| S26 | S | CLI command: `noir lab dataset validate` (discovered) | PRESENT | VERIFIED_TESTS | L4 | Supporting ML infrastructure | cli/cmd/lab.go:139-158 |
| S27 | S | CLI command: `noir lab report` (discovered) | PRESENT | STATIC_VERIFIED | L2 | Conventional software automation | cli/cmd/lab.go:185-202 |
| S28 | S | CLI command: `noir fault` (`list\|containers\|inject\|listen`) (discovered) | PARTIAL | STATIC_VERIFIED | L3 | Conventional software automation | cli/cmd/fault.go:48-762 |
| S29 | S | CLI command: `noir analyze` (discovered) | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | cli/cmd/analyze.go:22-154 |
| S30 | S | CLI command: `noir scan` (discovered) | PRESENT | VERIFIED_TESTS | L3 | Deterministic rule-based intelligence | cli/cmd/scan.go:21-106 |
| S31 | S | CLI command: `noir run` (discovered) | PARTIAL | STATIC_VERIFIED | L2 | Conventional software automation | cli/cmd/run.go:21-280 |
| T01 | T | AI regression draft interface | PRESENT | STATIC_VERIFIED | L3 | Deterministic rule-based intelligence | frontend/src/components/RegressionDraftReview.tsx:1-194 |
| T02 | T | Regression draft editing | PRESENT | STATIC_VERIFIED | L3 | Conventional software automation | frontend/src/components/RegressionDraftReview.tsx:48-156 |
| T03 | T | Human approval interface | PRESENT | STATIC_VERIFIED | L3 | Conventional software automation | frontend/src/components/RegressionPilot.tsx:71-200 |
| T04 | T | AI failure analysis interface | PARTIAL | STATIC_VERIFIED | L3 | Deterministic rule-based intelligence | frontend/src/pages/ChaosExperimentReportPage.tsx:573-621,1019 |
| T05 | T | Run review history | PRESENT | STATIC_VERIFIED | L3 | Conventional software automation | frontend/src/components/IntelligenceStatusPanel.tsx:95-144 |
| T06 | T | Execution decision explanations | PRESENT | STATIC_VERIFIED | L3 | Deterministic rule-based intelligence | frontend/src/components/IntelligenceStatusPanel.tsx:100-135 |
| T07 | T | Failure probability visualization | PARTIAL | STATIC_VERIFIED | L2 | Classical machine learning | frontend/src/components/ModelRegistryWorkspace.tsx:255-285 |
| T08 | T | Anomaly detection dashboard | PARTIAL | STATIC_VERIFIED | L2 | Classical machine learning | frontend/src/components/AnomalyWorkspace.tsx:1-132 |
| T09 | T | Anomaly event management | BROKEN | STATIC_VERIFIED | L1 | Conventional software automation | frontend/src/components/AnomalyWorkspace.tsx:42-50 (`handleAction`) |
| T10 | T | Intelligent test recommendations | PRESENT | STATIC_VERIFIED | L3 | Deterministic rule-based intelligence | frontend/src/components/PullRequestTests.tsx:1-135 |
| T11 | T | Experiment recommendations | PRESENT | STATIC_VERIFIED | L3 | Deterministic rule-based intelligence | frontend/src/components/FaultInjectionPanel.tsx:850-940 |
| T12 | T | Campaign creation and management | PARTIAL | STATIC_VERIFIED | L3 | Conventional software automation | frontend/src/components/CampaignWorkspace.tsx:1-662 |
| T13 | T | Campaign progress visualization | PRESENT | STATIC_VERIFIED | L3 | Conventional software automation | frontend/src/components/CampaignWorkspace.tsx:430-662 |
| T14 | T | Campaign evidence visualization | PRESENT | STATIC_VERIFIED | L3 | Conventional software automation | frontend/src/components/CampaignWorkspace.tsx:520-662 |
| T15 | T | Breakpoint campaign visualization | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | frontend/src/components/NoirLabWorkspace.tsx:1-226 (no breakpoint API or UI) |
| T16 | T | Combined fault visualization | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | frontend/src/components/NoirLabWorkspace.tsx |
| T17 | T | Dataset management interface | BROKEN | STATIC_VERIFIED | L2 | Supporting ML infrastructure | frontend/src/components/NoirLabWorkspace.tsx:77-226 |
| T18 | T | Model training interface | BROKEN | STATIC_VERIFIED | L1 | Classical machine learning | frontend/src/components/ModelRegistryWorkspace.tsx:75-97,150-185 |
| T19 | T | Model registry interface | PARTIAL | STATIC_VERIFIED | L2 | Conventional software automation | frontend/src/components/ModelRegistryWorkspace.tsx:1-290 |
| T20 | T | Model evaluation dashboard | PARTIAL | STATIC_VERIFIED | L2 | Classical machine learning | frontend/src/components/ModelRegistryWorkspace.tsx:122-143,200-290 |
| T21 | T | Model approval and deployment interface | BROKEN | STATIC_VERIFIED | L1 | Conventional software automation | frontend/src/components/ModelRegistryWorkspace.tsx:99-120,210-238 |
| T22 | T | Drift monitoring interface | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | frontend/src/components/ModelRegistryWorkspace.tsx:1-290 |
| T23 | T | Model comparison interface | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | frontend/src/components/ModelRegistryWorkspace.tsx:1-290 |
| T24 | T | Model rollback and quarantine interface | BROKEN | STATIC_VERIFIED | L1 | Conventional software automation | frontend/src/components/ModelRegistryWorkspace.tsx:99-120,225-235 |
| T25 | T | Reliability intelligence dashboard | PARTIAL | STATIC_VERIFIED | L3 | Conventional software automation | frontend/src/pages/ProjectAnalyticsPage.tsx:65-74,147-156 |
| T26 | T | Loading, empty and error states | PARTIAL | STATIC_VERIFIED | L3 | Conventional software automation | frontend/src/components/AnomalyWorkspace.tsx |
| T27 | T | Actual API connectivity instead of mock data | PARTIAL | STATIC_VERIFIED | L3 | Conventional software automation | frontend/src/pages/AdminDashboard.tsx:30-47,110-137 |
| T28 | T | Project-specific access control | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/projects/views.py:17-47 (`get_project_with_permission`) |
| U01 | U | Intelligence features operating against real applications | PARTIAL | VERIFIED_TESTS | L3 | Hybrid (rule-based + ML + automation) | cli/cmd/fault.go |
| U02 | U | Dockerized application integration | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | cli/internal/detector/docker_detector.go:1-395 |
| U03 | U | Real network fault injection | PRESENT | STATIC_VERIFIED | L3 | Conventional software automation | cli/internal/faults/executors/network.go:1-262 |
| U04 | U | Real resource pressure injection | PRESENT | STATIC_VERIFIED | L3 | Conventional software automation | cli/internal/faults/executors/stress.go:1-256 |
| U05 | U | Real dependency failure injection | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | cli/internal/faults/registry.go:17-68 (6 executors only) |
| U06 | U | Real application telemetry collection | PARTIAL | VERIFIED_TESTS | L3 | Supporting ML infrastructure | cli/internal/telemetry/collector.go:50-100 |
| U07 | U | Actual latency measurement | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | cli/internal/faults/experiment.go:180-250 |
| U08 | U | Percentile-based latency measurements | PRESENT | VERIFIED_TESTS | L4 | Statistical prediction | cli/internal/faults/experiment.go:470-550 (`computeDistribution`) |
| U09 | U | Traffic-window-based reliability analysis | PARTIAL | VERIFIED_TESTS | L3 | Statistical prediction | backend/apps/telemetry/models.py:63-93 (`ObservationWindowRecord`) |
| U10 | U | Application health monitoring | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | cli/internal/faults/experiment.go:180-250 |
| U11 | U | Integration with application observability systems | PARTIAL | VERIFIED_TESTS | L2 | Supporting ML infrastructure | backend/apps/telemetry/otel.py:1-137 (`normalize_otel_payload`) |
| U12 | U | Distributed tracing integration | PARTIAL | VERIFIED_TESTS | L2 | Supporting ML infrastructure | backend/apps/telemetry/models.py:194-195 (`trace_id`, `span_id`) |
| U13 | U | Metrics and logs correlation | PARTIAL | VERIFIED_TESTS | L2 | Supporting ML infrastructure | backend/apps/telemetry/models.py:12-217 |
| U14 | U | Git repository integration | PARTIAL | STATIC_VERIFIED | L2 | Conventional software automation | cli/cmd/recommend.go:42-60 |
| U15 | U | Pull request integration | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/projects/pr_selection.py |
| U16 | U | CI/CD reliability gates | PARTIAL | STATIC_VERIFIED | L2 | Conventional software automation | .github/workflows/verify.yml:22 (`python manage.py test apps.projects` only) |
| U17 | U | Automated regression execution in CI | PARTIAL | VERIFIED_TESTS | L2 | Conventional software automation | cli/cmd/regression.go |
| U18 | U | Intelligent test selection in CI | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | .github/workflows/verify.yml |
| U19 | U | Background experiment execution | PARTIAL | VERIFIED_TESTS | L3 | Autonomous orchestration | backend/apps/campaigns/coordinator.py (async runner poll/dispatch) |
| U20 | U | Concurrent campaign management | PRESENT | VERIFIED_TESTS | L4 | Autonomous orchestration | backend/apps/campaigns/safety.py:37,70-75 |
| U21 | U | Persistent job state | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/campaigns/models.py:30-338 |
| U22 | U | Recovery from interrupted executions | PRESENT | VERIFIED_TESTS | L4 | Autonomous orchestration | backend/apps/campaigns/coordinator.py:88-179,1050-1118 |
| U23 | U | Multi-project isolation | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/projects/views.py:17-47 |
| U24 | U | Real-world benchmarking | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/tests.py (uses `LabExperimentRunner` synthetic data) |
| U25 | U | Validation against multiple application architectures | PARTIAL | VERIFIED_TESTS | L2 | Conventional software automation | cli/internal/lynx/profiler_test.go (Python/Django, Node/React) |
| V01 | V | Authentication enforcement | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | backend/backend/settings.py:111-146 |
| V02 | V | Project-level authorization | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/projects/views.py:17-47 |
| V03 | V | Role-based access control | PARTIAL | VERIFIED_TESTS | L2 | Conventional software automation | backend/apps/users/permissions.py:4-13 (`IsAdmin`) |
| V04 | V | AI credential protection | PRESENT | VERIFIED_TESTS | L5 | Conventional software automation | backend/apps/intelligence/redaction.py:1-21 |
| V05 | V | Sensitive log redaction | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/intelligence/redaction.py:1-21 |
| V06 | V | Prompt injection protection | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/intelligence/templates.py |
| V07 | V | Structured AI output validation | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/projects/regression_drafts.py:18-36 |
| V08 | V | Generated code sandboxing | PARTIAL | VERIFIED_TESTS | L2 | Conventional software automation | backend/apps/projects/regression_execution.py:16-42 |
| V09 | V | Protection against arbitrary command execution | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | cli/cmd/regression.go:199-235,310-330 |
| V10 | V | Human approval before executing generated tests | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/projects/regression_execution.py:99-124 |
| V11 | V | Human approval before dangerous experiments | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/campaigns/safety.py:47-63 |
| V12 | V | Fault intensity limits | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/campaigns/safety.py:118-175 |
| V13 | V | Fault duration limits | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/projects/serializers.py:365-372 |
| V14 | V | Campaign execution limits | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/campaigns/serializers.py:41-47 |
| V15 | V | Emergency cancellation | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/campaigns/coordinator.py:320-397 |
| V16 | V | Automatic fault cleanup | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | cli/internal/faults/executors/network.go |
| V17 | V | Automatic recovery checks | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | noir-lab/breakpoint_campaign.py:56-57 |
| V18 | V | Model deployment approval gates | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/registry.py:13-77 |
| V19 | V | Audit logs | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/models.py:83-97,100-148,210-250 |
| V20 | V | AI decision traceability | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/intelligence/models.py:9-94 |
| V21 | V | Model artifact security | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/ml_models/artifacts.py:11-85 |
| V22 | V | Dataset privacy protection | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/telemetry/contracts.py:79-100 |
| V23 | V | Cross-project data leakage prevention | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/predict_pipeline.py:198,415 |
| V24 | V | External provider timeout handling | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/accounts/services/github.py:30,50 (`timeout=10`) |
| V25 | V | Rate limiting | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | backend/backend/settings.py:118-129 |
| V26 | V | Inference failure handling | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/intelligence/controller.py:124-160 |
| V27 | V | Safe deterministic fallback | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/intelligence/policies.py:16-166 |
| V28 | V | Protection against unsafe autonomous actions | PRESENT | VERIFIED_TESTS | L4 | Deterministic rule-based intelligence | backend/apps/projects/experiment_recommendations.py:147 |
| W01 | W | Automated regression generation tests | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/projects/test_regression_drafts.py |
| W02 | W | AI analysis tests | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/projects/test_report_engine.py |
| W03 | W | Adaptive loop tests | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/intelligence/tests.py |
| W04 | W | Noir-Predict tests | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/tests.py:140-265 |
| W05 | W | Noir-Detect tests | PRESENT | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/tests.py:94-106,302-462 |
| W06 | W | Noir-Diagnose tests | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/tests.py (no diagnose tests) |
| W07 | W | Noir-Plan tests | PARTIAL | VERIFIED_TESTS | L2 | Conventional software automation | backend/apps/projects/test_ai_recommendations.py (2 tests) |
| W08 | W | Breakpoint search tests | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/lab/tests.py:46-68 |
| W09 | W | Combined fault attribution tests | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/lab/tests.py:46-58 |
| W10 | W | Autonomous campaign tests | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/campaigns/tests.py |
| W11 | W | Dataset pipeline tests | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/lab/tests.py:69-208 |
| W12 | W | Model registry tests | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/tests.py:107-265 |
| W13 | W | Model governance tests | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/tests.py:140-265,367-388 |
| W14 | W | Drift monitoring tests | PRESENT | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/ml_models/tests.py:235-260 |
| W15 | W | Model rollback tests | PRESENT | VERIFIED_TESTS | L4 | Conventional software automation | backend/apps/ml_models/tests.py:107-139 |
| W16 | W | Security and authorization tests | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/projects/test_websocket_consumer.py |
| W17 | W | CLI integration tests | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | cli/cmd/campaign_test.go |
| W18 | W | Frontend integration tests | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | frontend/package.json:6-14 (`scripts`: no `test` script) |
| W19 | W | End-to-end workflow tests | PARTIAL | BLOCKED | L1 | Conventional software automation | test/run_tests.py |
| W20 | W | Performance benchmarks | PARTIAL | VERIFIED_TESTS | L2 | Conventional software automation | backend/apps/telemetry/tests.py:145-165 |
| W21 | W | ML inference latency benchmarks | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/tests.py (no latency assertions or benchmarks) |
| W22 | W | Model accuracy and quality benchmarks | PARTIAL | VERIFIED_TESTS | L3 | Classical machine learning | backend/apps/ml_models/tests.py:185-462 |
| W23 | W | Adaptive versus fixed execution benchmarks | PARTIAL | VERIFIED_TESTS | L3 | Statistical prediction | backend/apps/ml_models/simulator.py:13-128 |
| W24 | W | Search efficiency benchmarks | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | noir-lab/breakpoint_campaign.py |
| W25 | W | Fault detection coverage benchmarks | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/tests.py (tests single-run detection recall only) |
| W26 | W | Failure discovery efficiency benchmarks | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/campaigns/tests.py |
| W27 | W | Synthetic versus real-world evaluation | NOT_PRESENT | STATIC_VERIFIED | L0 | Not applicable | backend/apps/ml_models/tests.py |
| W28 | W | Reproducible benchmark execution | PARTIAL | VERIFIED_TESTS | L3 | Conventional software automation | backend/apps/ml_models/tests.py |
| W29 | W | CI-integrated automated verification | PARTIAL | STATIC_VERIFIED | L2 | Conventional software automation | .github/workflows/verify.yml:21-30 |

---

## Section 3 — Category-Level Completion

| Category | Total | Present | Partial | Missing | Other | Implementation coverage | Verification coverage |
|---|---:|---:|---:|---:|---:|---:|---:|
| A — Generative AI and regression test generation | 21 | 11 | 8 | 2 | 0 | 52.4% | 85.7% |
| B — AI analysis, diagnosis and reporting | 21 | 12 | 9 | 0 | 0 | 57.1% | 95.2% |
| C — AI execution loop | 20 | 13 | 7 | 0 | 0 | 65.0% | 95.0% |
| D — Noir-Predict: Failure probability prediction | 27 | 20 | 4 | 3 | 0 | 74.1% | 88.9% |
| E — Noir-Detect: Anomaly detection | 25 | 14 | 8 | 2 | 1 | 56.0% | 88.0% |
| F — Noir-Diagnose: Intelligent failure diagnosis | 19 | 2 | 9 | 8 | 0 | 10.5% | 57.9% |
| G — Noir-Plan: Intelligent experiment planning | 18 | 8 | 9 | 1 | 0 | 44.4% | 94.4% |
| H — Intelligent test recommendation and selection | 16 | 7 | 5 | 4 | 0 | 43.8% | 62.5% |
| I — Adaptive execution policy | 20 | 15 | 4 | 1 | 0 | 75.0% | 95.0% |
| J — Noir-Explore: Intelligent breakpoint discovery | 36 | 21 | 8 | 7 | 0 | 58.3% | 75.0% |
| K — Combined fault intelligence | 17 | 10 | 2 | 5 | 0 | 58.8% | 70.6% |
| L — Autonomous reliability campaigns | 26 | 11 | 9 | 6 | 0 | 42.3% | 76.9% |
| M — Noir Lab and training environment | 28 | 25 | 2 | 0 | 1 | 89.3% | 92.9% |
| N — Telemetry and dataset infrastructure | 30 | 24 | 6 | 0 | 0 | 80.0% | 100.0% |
| O — Machine learning training infrastructure | 22 | 15 | 6 | 1 | 0 | 68.2% | 95.5% |
| P — Model registry and MLOps | 31 | 27 | 3 | 0 | 1 | 87.1% | 96.8% |
| Q — Model monitoring and continuous learning | 26 | 9 | 8 | 9 | 0 | 34.6% | 65.4% |
| R — Removal of external AI dependencies | 18 | 13 | 5 | 0 | 0 | 72.2% | 94.4% |
| S — CLI intelligence integration | 31 | 24 | 6 | 0 | 1 | 77.4% | 64.5% |
| T — Frontend intelligence features | 28 | 10 | 9 | 4 | 5 | 35.7% | 3.6% |
| U — Real-world reliability and production integration | 25 | 8 | 13 | 4 | 0 | 32.0% | 68.0% |
| V — Safety, security and governance | 28 | 19 | 9 | 0 | 0 | 67.9% | 100.0% |
| W — Benchmarking and validation | 29 | 13 | 9 | 7 | 0 | 44.8% | 69.0% |
| **Total** | **562** | **331** | **158** | **64** | **9** | **58.9%** | **79.4%** |

*Note: "Other" counts `PLACEHOLDER` (0), `DISCONNECTED` (0), and `BROKEN` (9) items.*

---

## Section 4 — Detailed Feature Audit

### Category A — Generative AI and regression test generation

### A01 — AI-powered regression test generation from failed fault experiments

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Generates structured pytest regression drafts from failed fault experiment criteria using deterministic templates in `FAULT_TEMPLATES`, not an LLM or ML generator.

Evidence:
- backend/apps/projects/regression_drafts.py:89-165 (`TestDraftView.post`)
- backend/apps/intelligence/templates.py:19-56,116-153 (`FAULT_TEMPLATES`, `generate_fault_criterion_draft`)
- POST `/api/project/<id>/faults/<fault_id>/test-drafts/`
- `backend/apps/projects/models.py:220-234` (`RegressionTestDraft`)
- `backend/apps/projects/test_regression_drafts.py` (4 tests)

Execution flow:
Frontend or API client calls `POST .../faults/<id>/test-drafts/` with `criterion_index`, `criterion`, and optional `expected_behavior`. `TestDraftView.post` recomputes `generate_experiment_report(fault)`, checks `passed is False`, extracts parameters/evidence, and calls `generate_fault_criterion_draft()`.

Runtime verification:
Passed via `manage.py test apps` (164 tests OK, including `test_regression_drafts.py`).

Limitations:
Uses 6 fixed templates (`container_stop`, `container_restart`, `network_delay`, `network_loss`, `cpu_stress`, `memory_stress`); unsupported fault types return HTTP `400 unsupported_fault_template`; no generative AI model is used.

Missing components:
Generative or generalized synthesis for arbitrary fault types and direct multi-step test body synthesis.

Dependencies:
Django, `chaos_reporting.generate_experiment_report`, `intelligence.templates`, `intelligence.redaction`.

Recommended next action:
Keep deterministic template safety while expanding supported fault templates or optional local structured synthesis.

### A02 — Regression generation from individual failed experiment criteria

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Drafts are keyed per `(fault, criterion_index)` and explicitly reject criteria where `passed` is not `False`.

Evidence:
- backend/apps/projects/regression_drafts.py:114-127 (`TestDraftView.post`)
- backend/apps/projects/models.py:225-232 (`RegressionTestDraft` unique constraint `unique_fault_draft_criterion`)
- frontend/src/components/RegressionDraftReview.tsx:158-194
- backend/apps/projects/test_regression_drafts.py

Execution flow:
`TestDraftView.post` indexes `report['criteria'][criterion_index]`, confirms `passed is False` and exact criterion text match, and creates one `RegressionTestDraft` per failed criterion.

Runtime verification:
Passed in `test_regression_drafts.py` during `manage.py test apps`.

Limitations:
Idempotent `get_or_create` returns existing draft without regenerating if criterion already drafted.

Missing components:
Per-criterion draft regeneration trigger.

Dependencies:
`FaultInjection`, `generate_experiment_report`.

Recommended next action:
Add explicit regenerate action if criterion context changes.

### A03 — Automatic extraction of experiment hypotheses, expected behavior and actual behavior

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Extracts `actual`, `observed_behavior`, `criterion_expected`, `report_expected`, and fault parameters from `generate_experiment_report(fault)`, but requires caller-supplied `expected_behavior` when missing from the report.

Evidence:
- backend/apps/projects/regression_drafts.py:128-149 (`TestDraftView.post`)
- backend/apps/projects/chaos_reporting.py:191-327 (`HypothesisEvaluator`)
- frontend/src/components/RegressionDraftReview.tsx:81,143-145

Execution flow:
Reads `criteria[index]` (`actual`, `expected`) and `hypothesis` (`expected_behavior`, `observed_behavior`); raises `400 expected_behavior_required` if none is present and caller did not provide `expected_behavior`.

Runtime verification:
Passed in `test_regression_drafts.py`.

Limitations:
Cannot infer expected behavior from application source code or specs when absent in fault metadata.

Missing components:
Automatic extraction of expected SLOs from project profile or OpenAPI/code specs.

Dependencies:
`chaos_reporting`, `FaultInjection.config`.

Recommended next action:
Attach explicit SLO expectations at fault creation time so drafts require less manual input.

### A04 — Evidence-grounded generation using experiment logs and observations

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Grounds drafts in summarized report `criteria`, `observed_behavior`, and numeric fault parameters, but intentionally excludes raw `FaultInjectionLog` lines and raw probe observation arrays.

Evidence:
- backend/apps/projects/regression_drafts.py:130-149
- backend/apps/intelligence/templates.py:116-153
- backend/apps/projects/models.py:195-205 (`FaultInjectionLog`)

Execution flow:
Constructs redacted `evidence` dict from report fields and passes it to `generate_fault_criterion_draft()`; `FaultInjectionLog` is never queried during draft generation.

Runtime verification:
Passed in `test_regression_drafts.py`.

Limitations:
Does not inspect raw stdout/stderr log lines or raw HTTP probe timestamps from `FaultInjectionLog`.

Missing components:
Structured log-line and probe-window extraction into draft evidence.

Dependencies:
`FaultInjection`, `intelligence.redaction.redact_sensitive`.

Recommended next action:
Include redacted summary pointers to `FaultInjectionLog` / `TelemetryObservation` IDs in draft evidence.

### A05 — Structured regression test drafts containing setup, actions and assertions

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Stores and returns structured JSON `content` with `setup`, `action`, `assertion`, `evidence_references`, and `open_questions`.

Evidence:
- backend/apps/projects/regression_drafts.py:18-36 (`DraftContent`)
- backend/apps/intelligence/templates.py:116-153,246-273
- backend/apps/projects/models.py:224 (`RegressionTestDraft.content`)

Execution flow:
`generate_fault_criterion_draft` and `generate_requirement_draft` populate all five keys, validated by `DraftContent` before persistence.

Runtime verification:
Passed in `test_regression_drafts.py` and `test_requirements.py`.

Limitations:
Fields are descriptive prose/instructions for mapping, not directly executable Python code.

Missing components:
None for the structured draft schema itself.

Dependencies:
`DraftContent` serializer, `RegressionTestDraft` model.

Recommended next action:
Maintain schema parity as additional fault/requirement templates are added.

### A06 — Evidence references attached to generated drafts

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Requires non-empty `evidence_references` (1–12 keys) that strictly reference keys present in the draft's `evidence` object, including `expected_ref` and all `decision_*` keys.

Evidence:
- backend/apps/projects/regression_drafts.py:26-36 (`DraftContent.validate`)
- backend/apps/intelligence/templates.py:137-153,260-273

Execution flow:
On `POST` and `PATCH`, `DraftContent.validate()` verifies every reference exists in `evidence` and mandatory expectation/decision references are included.

Runtime verification:
Passed in `test_regression_drafts.py` and `test_requirements.py`.

Limitations:
References point to summarized evidence keys rather than individual `TelemetryObservation` row IDs.

Missing components:
Row-level telemetry observation ID references.

Dependencies:
`DraftContent`, `RegressionTestDraft.evidence`.

Recommended next action:
Optionally attach `test_run_id` / `observation_ids` into `evidence`.

### A07 — Open questions and uncertainties included in generated drafts

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Generates explicit `open_questions` in drafts and blocks approval of requirement drafts until all `open_questions` are cleared.

Evidence:
- backend/apps/projects/regression_drafts.py:23,35
- backend/apps/projects/regression_execution.py:114-115 (`RegressionPilotView.post`)
- backend/apps/intelligence/templates.py:135,258-269

Execution flow:
Templates populate `open_questions` (e.g., fixture/SLO ambiguities); `RegressionPilotView` returns HTTP `409` if `intent=='approve'` on a requirement draft with non-empty `open_questions`.

Runtime verification:
Passed in `test_regression_drafts.py` and `test_requirements.py`.

Limitations:
Fault-sourced drafts allow approval even if `open_questions` is non-empty (only requirement drafts enforce empty `open_questions` at approval).

Missing components:
Consistent open-question gate for fault drafts if unresolved.

Dependencies:
`DraftContent`, `RegressionPilotView`.

Recommended next action:
Consider warning or gating approval on unresolved `open_questions` for fault drafts too.

### A08 — Schema validation of generated AI output

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Enforces strict DRF serializer validation (`DraftContent`) on generated/edited drafts and `validate_prediction_response` on intelligence provider outputs.

Evidence:
- backend/apps/projects/regression_drafts.py:18-36 (`DraftContent`)
- backend/apps/intelligence/contracts.py:115-165 (`validate_prediction_response`)
- backend/apps/intelligence/tests.py:1-120

Execution flow:
Every draft `POST`/`PATCH` passes through `DraftContent(context={'evidence': ..., 'expected_ref': ...})`; every intelligence provider response passes through `validate_prediction_response()`.

Runtime verification:
Passed in `intelligence/tests.py` and `test_regression_drafts.py`.

Limitations:
Validates template outputs and typed contracts rather than free-form LLM JSON.

Missing components:
None for current deterministic contracts.

Dependencies:
DRF serializers, `apps.intelligence.contracts`.

Recommended next action:
Reuse `validate_prediction_response` if future local generative models are added.

### A09 — Editable regression test drafts in the frontend

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Provides an inline editor (`CriterionEditor`) for `setup`, `action`, `assertion`, `evidence_references`, and `open_questions` with optimistic locking conflict handling.

Evidence:
- frontend/src/components/RegressionDraftReview.tsx:48-156 (`CriterionEditor`)
- frontend/src/pages/ChaosExperimentReportPage.tsx:1643
- frontend/src/components/RequirementsWorkspace.tsx:45-47
- PATCH `/api/project/<id>/faults/<fault_id>/test-drafts/`

Execution flow:
User edits draft fields in `CriterionEditor` and submits `PATCH` with `revision`; `409` conflicts display a discard/reload workflow.

Runtime verification:
Type-checked via `npm run lint`; browser E2E not run (no Selenium suite for drafts).

Limitations:
No visual diff viewer between revisions.

Missing components:
Side-by-side revision diff UI.

Dependencies:
`RegressionDraftReview.tsx`, `TestDraftView.patch`.

Recommended next action:
Add Playwright/Selenium coverage for `RegressionDraftReview` editing and 409 handling.

### A10 — Human approval workflow for generated tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Requires human preview of rendered pytest code and digest-verified `approve` action before persisting an immutable `ApprovedRegressionTest`.

Evidence:
- backend/apps/projects/regression_execution.py:99-124 (`RegressionPilotView.post`)
- backend/apps/projects/models.py:237-245 (`ApprovedRegressionTest`)
- frontend/src/components/RegressionPilot.tsx:71-199
- backend/apps/projects/test_regression_execution.py

Execution flow:
User previews rendered code (`intent='preview'`), receives SHA-256 `digest`, and submits `intent='approve'` with matching `digest` to create `ApprovedRegressionTest`.

Runtime verification:
Passed in `test_regression_execution.py`.

Limitations:
Single-approver workflow; no multi-reviewer sign-off.

Missing components:
Optional reviewer role check (e.g., maintainer-only approval).

Dependencies:
`RegressionPilotView`, `ApprovedRegressionTest`, `RegressionPilot.tsx`.

Recommended next action:
Consider optional team-level approver role restrictions for production suites.

### A11 — Regression draft rejection and regeneration

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No reject, discard, delete, or regenerate endpoint or status field exists for `RegressionTestDraft`.

Evidence:
- backend/apps/projects/regression_drafts.py:89-165 (`TestDraftView` has only `get`, `post`, `patch`; `post` returns existing draft if present)
- backend/apps/projects/models.py:220-234 (`RegressionTestDraft` has no `status` field)

Execution flow:
Calling `POST .../test-drafts/` on an already-drafted criterion returns the existing draft with HTTP `200` without regenerating it.

Runtime verification:
Confirmed by static inspection of `regression_drafts.py` and `requirements.py`.

Limitations:
Users cannot reject a bad draft or force regeneration after editing fault expectations.

Missing components:
Draft `status` (`DRAFT`/`REJECTED`), `DELETE` or `POST .../regenerate/` endpoint, and UI reject button.

Dependencies:
`TestDraftView`, `RegressionDraftReview.tsx`.

Recommended next action:
Add explicit reject/regenerate endpoint and status tracking on `RegressionTestDraft`.

### A12 — Regression draft versioning and revision history

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Conventional software automation

Description:
Maintains an integer `revision` counter with optimistic concurrency on `RegressionTestDraft` and immutable snapshots per `(draft, revision)` in `ApprovedRegressionTest`, but overwrites unapproved `RegressionTestDraft.content` in place.

Evidence:
- backend/apps/projects/models.py:220-245 (`RegressionTestDraft.revision`, `ApprovedRegressionTest`)
- backend/apps/projects/regression_drafts.py:185-198 (`TestDraftView.patch`)
- backend/apps/projects/test_regression_drafts.py

Execution flow:
`PATCH` atomically increments `revision` when `revision == draft.revision` and overwrites `content`; `ApprovedRegressionTest` keeps snapshots of approved revisions.

Runtime verification:
Passed in `test_regression_drafts.py` (409 on stale revision verified).

Limitations:
Prior unapproved edits are overwritten in `RegressionTestDraft` without a revision history table.

Missing components:
`RegressionTestDraftRevision` history table or audit log of draft edits.

Dependencies:
`RegressionTestDraft`, `ApprovedRegressionTest`.

Recommended next action:
Store immutable draft revision history records on `PATCH` if pre-approval audit trails are needed.

### A13 — Conversion of approved drafts into executable test code

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Deterministically renders a 5-line `pytest` function checking `request.getfixturevalue(fixture)[field] == expected` rather than translating the draft's `setup`/`action`/`assertion` text into arbitrary test code.

Evidence:
- backend/apps/projects/regression_execution.py:16-43 (`Mapping`, `render`)
- backend/apps/projects/test_regression_execution.py

Execution flow:
`render(draft, mapping)` injects validated `fixture`, `field`, and `expected` into a fixed `pytest` function template named `test_noir_draft_{pk}_r{rev}`.

Runtime verification:
Passed in `test_regression_execution.py`.

Limitations:
Requires the target repository's `conftest.py` to already implement the fixture executing the actual fault/scenario setup and returning a dict observation.

Missing components:
Automated fixture scaffolding or multi-step HTTP/CLI assertion rendering.

Dependencies:
`ApprovedRegressionTest`, `pytest` in target repo.

Recommended next action:
Provide starter `conftest.py` fixture templates or HTTP probe assertions in generated pytest code.

### A14 — Storage and retrieval of generated regression tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Persists drafts in `RegressionTestDraft` and approved code+SHA-256 snapshots in `ApprovedRegressionTest`, retrievable via `GET` APIs and campaign approved-test listings.

Evidence:
- backend/apps/projects/models.py:220-245
- backend/apps/projects/regression_drafts.py:89-92
- backend/apps/projects/regression_execution.py:84-98
- backend/apps/campaigns/views.py:85-111 (`CampaignApprovedTestsView`)

Execution flow:
GET endpoints return drafts, revisions, and downloadable/rendered pytest source with SHA-256 digests.

Runtime verification:
Passed in `test_regression_drafts.py`, `test_regression_execution.py`, and `campaigns/tests.py`.

Limitations:
CLI `noir campaign run` requires the approved `.py` file to also be saved locally on disk in the target repository.

Missing components:
Automatic CLI pull/sync of approved `.py` files into the local workspace.

Dependencies:
`RegressionTestDraft`, `ApprovedRegressionTest`.

Recommended next action:
Add `noir regression sync` to pull approved `.py` files from backend into `tests/`.

### A15 — CLI execution of approved regression tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`noir regression` and `noir campaign run` verify local `.py` files against backend SHA-256 digests, run `pytest --junitxml`, record `TestRun` + `RegressionExecution`, and ingest telemetry.

Evidence:
- cli/cmd/regression.go:195-295
- cli/cmd/campaign.go:218-290
- cli/cmd/regression_test.go:1-375
- cli/cmd/campaign_test.go:1-140

Execution flow:
Fetches approval digest from backend, checks SHA-256 of local test file, executes `pytest`, parses JUnit XML, and posts execution record.

Runtime verification:
Passed in `make -C cli test` (mocked backend HTTP in Go unit tests).

Limitations:
Only supports `pytest` (`pytest`, `py.test`, or `python -m pytest`); non-Python frameworks are unsupported for regression execution.

Missing components:
Multi-framework regression runners (Go `go test`, Jest/Vitest).

Dependencies:
Local `pytest` installation, Git working tree, backend API.

Recommended next action:
Support non-Python regression templates or containerized runner execution.

### A16 — Deterministic assertions independent of LLM judgments

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Generated pytest functions assert exact Python type and equality (`type(actual) is type(expected) and actual == expected`), and `JUnit` parsing determines pass/fail strictly deterministically.

Evidence:
- backend/apps/projects/regression_execution.py:33-42 (`render`)
- cli/cmd/regression.go:236-256 (`parseJUnitOutcome`)

Execution flow:
Pytest executes strict equality assertion; CLI distinguishes assertion mismatch (`failed`) from runner errors (`error`) via JUnit XML + `Noir expectation mismatch`.

Runtime verification:
Passed in `test_regression_execution.py` and `cli/cmd/regression_test.go`.

Limitations:
Exact equality (`==`) limits assertions to scalar values (no numeric threshold `<=` / range comparisons in `render()`).

Missing components:
Range/threshold assertion operators (`<=`, `>=`, `in`) for latency/SLO regressions.

Dependencies:
`pytest`, `ApprovedRegressionTest`.

Recommended next action:
Extend `Mapping` to support numeric threshold comparisons (`<= limit_ms`) safely.

### A17 — Automatic verification of generated regression tests

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
Approving a draft does not automatically run the generated pytest file against the codebase or lab fixture to verify it passes/reproduces the failure.

Evidence:
- backend/apps/projects/regression_execution.py:99-124 (`RegressionPilotView.post` only saves `ApprovedRegressionTest`)

Execution flow:
After `intent='approve'`, developer must manually download the `.py` file and invoke `noir regression` or a campaign.

Runtime verification:
Confirmed by inspecting `regression_execution.py` and `RegressionPilot.tsx`.

Limitations:
No automated pre-merge dry-run or fail-to-pass verification of newly approved regression tests.

Missing components:
Background verification job or CLI auto-verify hook on approval.

Dependencies:
`ApprovedRegressionTest`, `cli/cmd/regression.go`.

Recommended next action:
Add an optional verification run step upon approval or campaign creation.

### A18 — Linking regression execution results to originating fault experiments

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Links `RegressionExecution -> ApprovedRegressionTest -> RegressionTestDraft -> FaultInjection` (or `TestRequirement`) and `TestRun` + `ExecutionDecision`.

Evidence:
- backend/apps/projects/models.py:220-254
- backend/apps/projects/regression_execution.py:125-164
- backend/apps/intelligence/models.py:12-20

Execution flow:
`RegressionPilotView.record` links `RegressionExecution.approval` and `run`, while `ExecutionDecision` links both `run` and `regression_execution`.

Runtime verification:
Passed in `test_regression_execution.py` and `intelligence/tests.py`.

Limitations:
Requires originating `FaultInjection` or `TestRequirement` to remain in DB.

Missing components:
None.

Dependencies:
`RegressionExecution`, `ApprovedRegressionTest`, `RegressionTestDraft`.

Recommended next action:
Expose reverse lookup from `FaultInjection` report UI to all linked `RegressionExecution` runs.

### A19 — Regression test generation from natural-language acceptance criteria

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Supports 5 deterministic keyword templates (`retry_policy`, `timeout_fallback`, `outcome_display`, `error_rejection`, `recovery_health`); arbitrary natural language fails with HTTP `400 structured_input_required` asking for manual structured `behaviors`.

Evidence:
- backend/apps/projects/requirements.py:1-140 (`RequirementList`, `RequirementDetail`, `RequirementDrafts`)
- backend/apps/intelligence/templates.py:59-104,169-273 (`SUPPORTED_REQUIREMENT_TEMPLATES`, `analyze_requirement_text`)
- frontend/src/components/RequirementsWorkspace.tsx:100-143
- backend/apps/projects/test_requirements.py (2 tests)

Execution flow:
Splits text into clauses and matches keyword lists; if unmatched, rejects unless caller provides explicit `title` + exact substring `excerpt` + `questions`.

Runtime verification:
Passed in `test_requirements.py` (`manage.py test apps`).

Limitations:
Cannot understand arbitrary domain requirements outside the 5 hardcoded keyword patterns without human manual structuring.

Missing components:
Local NLP/SLM parser or broader deterministic grammar for arbitrary requirements.

Dependencies:
`TestRequirement`, `intelligence.templates`.

Recommended next action:
Document template grammar clearly in UI or integrate optional local structured parser.

### A20 — Regression test lifecycle management

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Covers draft creation, optimistic-locked editing, code preview, digest-locked approval, CLI/campaign execution, and review persistence, but lacks draft rejection, deprecation, or archival.

Evidence:
- backend/apps/projects/regression_drafts.py:89-199
- backend/apps/projects/regression_execution.py:84-164
- backend/apps/campaigns/models.py:106-143 (`CampaignTestItem`)
- backend/apps/projects/models.py:220-254

Execution flow:
Models progress from `RegressionTestDraft` -> `ApprovedRegressionTest` -> `RegressionExecution` / `CampaignTestItem`.

Runtime verification:
Passed in `test_regression_drafts.py`, `test_regression_execution.py`, `campaigns/tests.py`.

Limitations:
No soft-delete, deprecation, or supersession flags on `ApprovedRegressionTest` or `RegressionTestDraft`.

Missing components:
Lifecycle states (`DRAFT`, `APPROVED`, `DEPRECATED`, `ARCHIVED`, `REJECTED`) and cleanup endpoints.

Dependencies:
`RegressionTestDraft`, `ApprovedRegressionTest`.

Recommended next action:
Add status field and deprecation/archival actions for obsolete approved tests.

### A21 — Safe execution and sandboxing of generated code

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Conventional software automation

Description:
Input sanitization and `repr()` templating prevent arbitrary code injection during Python generation, and SHA-256 prevents local file tampering, **but** execution runs directly via host `pytest` without container, seccomp, or OS sandboxing.

Evidence:
- backend/apps/projects/regression_execution.py:16-42 (`Mapping`, `render`)
- cli/cmd/regression.go:199-235 (`exec.CommandContext` runs `pytest` directly on host)
- cli/cmd/campaign.go:220-245 (runs `pytest` directly on runner host)

Execution flow:
Backend constrains rendered code to `request.getfixturevalue(fixture)[field] == expected`; CLI verifies SHA-256 and spawns `pytest` directly on the host OS.

Runtime verification:
Digest tamper rejection verified in `TestAdaptiveLoopRejectsUnapprovedDigest` and `TestCampaignRejectsTamperedLocalTestFile` (`make -C cli test`).

Limitations:
Fixtures in the target repository's `conftest.py` execute unsandboxed with the runner user's full host privileges and network access.

Missing components:
Containerized/sandboxed pytest runner (e.g., ephemeral Docker container with `--network=none` or restricted capabilities).

Dependencies:
`cli/internal/docker/manager.go`, `pytest`.

Recommended next action:
Route `noir regression` / `noir campaign run` pytest execution into isolated Docker containers similar to `noir run`.

### Category B — AI analysis, diagnosis and reporting

### B01 — AI-powered analysis of fault experiment results

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Performs deterministic statistical and rule-based analysis of `FaultInjection` metrics (`chaos_reporting.py`), without ML or LLM inference.

Evidence:
- backend/apps/projects/chaos_reporting.py:1-1683 (`generate_experiment_report`)
- GET `/api/projects/<id>/faults/<fault_id>/report/`
- backend/apps/projects/test_report_engine.py (11 tests)

Execution flow:
Recomputes percentiles/deltas from `raw_observations`, evaluates hypotheses (`HypothesisEvaluator`), detects findings (`FindingDetector`), infers root causes (`RootCauseIndicator`), and outputs structured report.

Runtime verification:
Passed in `test_report_engine.py`, `test_measurement_engine.py`, `test_measurement_invariants.py`.

Limitations:
Purely deterministic rules; does not invoke `Noir-Predict`, `Noir-Detect`, or any learned diagnostic model.

Missing components:
ML-assisted anomaly/diagnostic enrichment on `FaultInjection` reports.

Dependencies:
`FaultInjection`, `chaos_reporting.py`.

Recommended next action:
Connect `AnomalyDetector` and `TelemetryIngestionPipeline` to `FaultInjection` completion.

### B02 — AI analysis of failed regression runs

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`LoopReview` invokes `DeterministicExecutionController` to produce a deterministic `DecisionExplanation` on regression runs; `model_available` is always `False`.

Evidence:
- backend/apps/projects/loop_review.py:23-56 (`LoopReview`)
- backend/apps/intelligence/controller.py:38-240 (`DeterministicExecutionController`)
- backend/apps/intelligence/reporting.py:16-146 (`build_decision_explanation`)
- backend/apps/intelligence/tests.py (11 tests)

Execution flow:
On `POST .../pilot/review/`, controller queries `default_registry` (returns `DeterministicUnavailableProvider`), runs `NoirPolicyEngine`, and writes structured `DecisionExplanation`.

Runtime verification:
Passed in `intelligence/tests.py` and `test_regression_execution.py`.

Limitations:
Does not analyze pytest tracebacks or connect to `NoirPredictPredictor` / `AnomalyDetector`.

Missing components:
Integration of `ml_models` predictors and traceback/telemetry analysis into `LoopReview`.

Dependencies:
`DeterministicExecutionController`, `NoirPolicyEngine`, `ExecutionDecision`.

Recommended next action:
Wire `NoirPredictPredictor` and `TemporalFeatureExtractor` into `DeterministicExecutionController`.

### B03 — Automated analysis of execution logs

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Conventional software automation

Description:
Parses and groups JUnit XML failure messages (`case_history.py`) and ingests OTel/structured logs (`telemetry/otel.py`), but does not analyze raw `FaultInjectionLog` or pytest stdout/stderr streams.

Evidence:
- backend/apps/projects/case_history.py:29-70,105-118 (`parse_report`, `FailureGroups`)
- backend/apps/telemetry/otel.py:1-137 (`normalize_otel_payload`)
- backend/apps/projects/models.py:195-205 (`FaultInjectionLog`)

Execution flow:
`JUnitImport` extracts `<failure>`/`<error>` messages; `FailureGroups` counts distinct messages; `FaultInjectionLog` only stores/streams raw lines.

Runtime verification:
Passed in `test_case_history.py` and `telemetry/tests.py`.

Limitations:
No log anomaly detection, stack-trace clustering, or regex/ML log parser for `FaultInjectionLog`.

Missing components:
Automated log parser/classifier over `FaultInjectionLog` and `StructuredLogEvent`.

Dependencies:
`TestCaseResult`, `StructuredLogEvent`, `FaultInjectionLog`.

Recommended next action:
Add structured log pattern extraction over `StructuredLogEvent` and `FaultInjectionLog`.

### B04 — Identification of abnormal observed behavior

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Identifies abnormal behavior via `FindingDetector` in chaos reports and hybrid MAD/IQR + `IsolationForest` in `AnomalyDetector`.

Evidence:
- backend/apps/projects/chaos_reporting.py:329-715 (`FindingDetector`)
- backend/apps/ml_models/detect_pipeline.py:252-437 (`AnomalyDetector`)
- backend/apps/ml_models/tests.py:302-462

Execution flow:
`AnomalyDetector.assess()` compares runtime metrics against `AnomalyBaseline` MAD z-scores (`>= 3.5`) and `IsolationForest` (`> threshold_score`), suppressing expected fault effects.

Runtime verification:
Passed in `ml_models/tests.py` and `test_report_engine.py`.

Limitations:
In production workflows, `AnomalyDetector` is only wired into `campaigns` and `/ml/anomalies/`, not manual `FaultInjection` or `noir regression`.

Missing components:
Wiring `AnomalyDetector` into `FaultInjection` reports and `noir regression`.

Dependencies:
`AnomalyBaseline`, `RegisteredModel` (`Noir-Detect`), `FindingDetector`.

Recommended next action:
Call `AnomalyDetector.assess()` from `ProjectFaultReportAPIView` / `LoopReview`.

### B05 — Generation of possible failure causes

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Generates rule-based `root_cause_indicators` in chaos reports and `suspected_causes` in `DecisionExplanation`.

Evidence:
- backend/apps/projects/chaos_reporting.py:717-779 (`RootCauseIndicator.infer_root_causes`)
- backend/apps/intelligence/reporting.py:67-115 (`build_decision_explanation`)
- backend/apps/projects/test_report_engine.py

Execution flow:
Matches finding IDs (`F-BASELINE-FAIL`, `F-CONN-DROP`, `F-LAT-SPIKE`, `F-HTTP-5XX`, `F-REC-SLOW`) and fault types to predefined root-cause explanations and confidence levels.

Runtime verification:
Passed in `test_report_engine.py` and `intelligence/tests.py`.

Limitations:
Strictly deterministic `if/elif` rule matching; cannot rank novel or multi-factor causes.

Missing components:
Data-driven diagnostic model (`Noir-Diagnose`).

Dependencies:
`FindingDetector`, `ExecutionObservation`.

Recommended next action:
Instrument failure-cause feedback loops to calibrate rule confidence or train `Noir-Diagnose`.

### B06 — Explicit uncertainty reporting

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Explicitly emits `uncertainties` in `DecisionExplanation`, `remaining_uncertainties` in `CampaignReport`, `INCONCLUSIVE` grades under sample gating, and `UNAVAILABLE` telemetry states.

Evidence:
- backend/apps/intelligence/reporting.py:42-135
- backend/apps/campaigns/reporting.py:153-163
- backend/apps/projects/chaos_reporting.py:55-68,215-260
- cli/internal/faults/experiment.go:530-545,620-660

Execution flow:
Every report/decision explicitly lists unverified assumptions (e.g., unavailable telemetry, `model_available=False`, insufficient sample counts `<10`/`<20`).

Runtime verification:
Passed in `intelligence/tests.py`, `campaigns/tests.py`, `test_measurement_invariants.py`, `cli/internal/faults/experiment_test.go`.

Limitations:
None in contract design.

Missing components:
Propagation of ML prediction confidence intervals into `DecisionExplanation`.

Dependencies:
`DecisionExplanation`, `CampaignReport`, `chaos_reporting`.

Recommended next action:
Expose prediction uncertainty/calibration intervals when `Noir-Predict` is active.

### B07 — Recommended diagnostic checks

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Emits ordered `next_checks` in `DecisionExplanation` and deduplicated `recommendations` in chaos reports.

Evidence:
- backend/apps/intelligence/reporting.py:70-115
- backend/apps/projects/chaos_reporting.py:782-895 (`RecommendationEngine`)

Execution flow:
Based on policy decision (`STOP_EXECUTION_ERROR`, `STOP_FAILURE`, `STOP_BUDGET_EXHAUSTED`) or chaos findings, populates concrete verification/remediation steps.

Runtime verification:
Passed in `intelligence/tests.py` and `test_report_engine.py`.

Limitations:
Static per-rule check lists rather than adaptive diagnostic test execution.

Missing components:
Automated execution of diagnostic follow-up checks.

Dependencies:
`DecisionExplanation`, `RecommendationEngine`.

Recommended next action:
Link `next_checks` to runnable `noir` CLI commands or diagnostic scenarios.

### B08 — Evidence-grounded explanations rather than unsupported conclusions

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Separates `observed_facts`, `suspected_causes`, `uncertainties`, `supporting_run_ids`, and `next_checks`, and enforces null preservation when metrics are unmeasured.

Evidence:
- backend/apps/intelligence/reporting.py:16-146
- backend/apps/projects/chaos_reporting.py:13-22,45-189
- backend/apps/ml_models/detect_pipeline.py:382-388

Execution flow:
Both `DecisionExplanation` and `AnomalyDetector` strictly distinguish observed data from inferred risk/severity and never fabricate `0.0` for missing telemetry.

Runtime verification:
Passed in `intelligence/tests.py`, `test_measurement_invariants.py`, `telemetry/tests.py`.

Limitations:
Frontend `ChaosExperimentReportPage.tsx:573-577,621,1019` and `ProjectReportsPage.tsx:968` still contain `8.15`/`8.0` visual fallback values when `baseline.mean_latency_ms` is null.

Missing components:
Remove hardcoded `8.15`/`8.0` UI display fallbacks in `ChaosExperimentReportPage.tsx` and `ProjectReportsPage.tsx`.

Dependencies:
`DecisionExplanation`, `MetricsAggregator`, `TelemetryObservation`.

Recommended next action:
Replace `8.15` UI fallback with `'Unavailable'` badge matching `TelemetryWorkspace.tsx`.

### B09 — Structured AI run review generation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Generates structured JSON `ExecutionDecision` + `DecisionExplanation` via `LoopReview` and `AdaptiveDecisionRecord` via `AdaptiveDecisionArbiter`.

Evidence:
- backend/apps/intelligence/controller.py:140-239
- backend/apps/projects/loop_review.py:23-56
- backend/apps/ml_models/adaptive_engine.py:175-205

Execution flow:
Generates versioned (`schema_version='1.0.0'`) decision/explanation payloads on regression review or campaign attempt completion.

Runtime verification:
Passed in `intelligence/tests.py` and `ml_models/tests.py`.

Limitations:
Split across two separate review schemas (`ExecutionDecision` for Phase 7 vs `AdaptiveDecisionRecord` for Phase 13).

Missing components:
Unified review schema merging deterministic policy and ML adaptive explanations.

Dependencies:
`ExecutionDecision`, `AdaptiveDecisionRecord`.

Recommended next action:
Unify `ExecutionDecision` and `AdaptiveDecisionRecord` serialization in `LoopReview`.

### B10 — Persistent storage of AI reviews

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Persists reviews idempotently in `ExecutionDecision`, `RegressionExecution.insight`, and `AdaptiveDecisionRecord`.

Evidence:
- backend/apps/intelligence/models.py:9-94 (`ExecutionDecision`)
- backend/apps/projects/models.py:249 (`RegressionExecution.insight`)
- backend/apps/ml_models/models.py:210-250 (`AdaptiveDecisionRecord`)

Execution flow:
`ExecutionDecision` uses a 1:1 link to `TestRun` and `RegressionExecution` for idempotent retrieval; `AdaptiveDecisionRecord` stores per-attempt ML/statistical decisions.

Runtime verification:
Passed in `intelligence/tests.py` (`dev.sqlite3` holds 4 `ExecutionDecision` and 16 `AdaptiveDecisionRecord` rows).

Limitations:
Dual persistence tables (`ExecutionDecision` vs `AdaptiveDecisionRecord`).

Missing components:
Single consolidated audit view.

Dependencies:
Django ORM.

Recommended next action:
Surface both tables cleanly in a unified review timeline.

### B11 — AI review history in the CLI

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Conventional software automation

Description:
`noir regression` prints the latest `LoopReview` JSON and `noir campaign report` prints per-attempt decision history, while `noir policy inspect` prints `recent_decisions` — but there is no CLI command to query `GET /intelligence/decisions/`.

Evidence:
- cli/cmd/regression.go:175-182
- cli/cmd/campaign.go:454-471
- cli/cmd/ml_commands.go:262-278 (`noir policy inspect`)
- backend/apps/intelligence/urls.py:7 (`decisions/`)

Execution flow:
Operators inspect latest reviews inline after `noir regression` or via `noir policy inspect` / `noir campaign report`.

Runtime verification:
Tested via `regression_test.go` and `campaign_test.go`.

Limitations:
No `noir intelligence decisions` or `noir regression history` CLI command exists.

Missing components:
Dedicated CLI subcommand calling `GET /api/project/<id>/intelligence/decisions/`.

Dependencies:
`cli/cmd/`, `IntelligenceDecisionListView`.

Recommended next action:
Add `noir regression history` or `noir intelligence decisions` CLI command.

### B12 — AI review history in the frontend

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`IntelligenceStatusPanel` renders `recent_decisions` from `/intelligence/status/`, `RegressionPilot` renders persisted `insight`/`decision_record`, and `ModelRegistryWorkspace` renders `AdaptivePoliciesView.recent_decisions`.

Evidence:
- frontend/src/components/IntelligenceStatusPanel.tsx:1-144
- frontend/src/components/RegressionPilot.tsx:163-195
- frontend/src/components/ModelRegistryWorkspace.tsx:240-290

Execution flow:
Pages mount these components on `ProjectAnalyticsPage` and `ChaosExperimentReportPage` / `RequirementsWorkspace`.

Runtime verification:
TypeScript lint passed; not runtime-tested in live browser.

Limitations:
`IntelligenceStatusPanel` lacks an initial loading spinner and omits `checkAndRefreshToken()`.

Missing components:
Loading state and token refresh guard in `IntelligenceStatusPanel.tsx`.

Dependencies:
`/intelligence/status/`, `/ml/policies/`.

Recommended next action:
Add loading skeleton and `checkAndRefreshToken()` before fetch.

### B13 — Run ID and experiment ID traceability

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Full foreign-key/ID traceability links `TestRun`, `RegressionExecution`, `ExecutionDecision`, `ApprovedRegressionTest`, `RegressionTestDraft`, `FaultInjection`, `TestingCampaign`, `ExecutionAttempt`, and `CampaignReport`.

Evidence:
- backend/apps/intelligence/models.py:11-22
- backend/apps/projects/models.py:220-254
- backend/apps/campaigns/models.py:145-190
- backend/apps/campaigns/reporting.py:130-152

Execution flow:
Every decision and campaign report item carries `run_id`, `attempt_uid`, `request_id`, and links back to originating `fault_id` or `requirement_id`.

Runtime verification:
Passed in `intelligence/tests.py`, `campaigns/tests.py`, `test_regression_execution.py`.

Limitations:
`LabBreakpointView` stores only `TestRun` without a `LabExperimentRun` row.

Missing components:
Cross-link `LabBreakpointView` `TestRun` to a structured lab experiment model if desired.

Dependencies:
Django ORM foreign keys and `UUIDField`s.

Recommended next action:
Maintain strict ID propagation across any future diagnostic workflows.

### B14 — Flaky-test detection

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
`FlakyCandidates` detects test cases exhibiting both `passed` and `failed` outcomes on the exact same clean (`dirty=False`) commit SHA and environment.

Evidence:
- backend/apps/projects/case_history.py:100-136 (`comparable`, `FlakyCandidates`)
- backend/apps/projects/models.py:77-122 (`TestRun`, `TestCaseResult`)
- frontend/src/components/CaseHistory.tsx:1-174
- backend/apps/projects/test_case_history.py (2 tests)

Execution flow:
Imports JUnit XML via `POST .../case-history/junit/`, filters `dirty=False` non-empty `commit`/`environment`, and aggregates `passes > 0 and failures > 0` per `(test_id, commit, environment)`.

Runtime verification:
Passed in `test_case_history.py` (`manage.py test apps`).

Limitations:
Requires clean git working trees (`dirty=False`) and explicit `series`/`attempt` JUnit uploads.

Missing components:
Automatic flaky-test tagging during `noir campaign` and `noir test` runs.

Dependencies:
`TestRun`, `TestCaseResult`.

Recommended next action:
Automatically populate `TestCaseResult` rows from `noir campaign run` / `noir test` JUnit outputs.

### B15 — AI-assisted flaky-test triage

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Deterministic rule-based intelligence

Description:
`FlakyCandidates.post` + `build_failure_group_summary` groups failure messages deterministically by frequency and explicitly states it does not diagnose root cause.

Evidence:
- backend/apps/projects/case_history.py:133-136 (`FlakyCandidates.post`)
- backend/apps/intelligence/reporting.py:190-214 (`build_failure_group_summary`)
- frontend/src/components/CaseHistory.tsx:100-120

Execution flow:
Aggregates top 5 distinct failure messages across failed runs for `(commit, environment)` and returns counts + example run ID.

Runtime verification:
Passed in `test_case_history.py`.

Limitations:
No ML clustering, log correlation, or root-cause classification of why the test flaked.

Missing components:
Correlation of flaky candidates with resource/latency telemetry or `Noir-Diagnose`.

Dependencies:
`TestCaseResult`, `build_failure_group_summary`.

Recommended next action:
Correlate flaky `TestRun` windows with `ExecutionTelemetrySummary` spikes.

### B16 — Distinction between infrastructure failures and application failures

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Separates `STOP_EXECUTION_ERROR` (runner/fixture/env error) vs `STOP_FAILURE` (assertion mismatch), JUnit `<error>` vs `<failure>`, `F-BASELINE-FAIL`, and `CampaignReport` `assertion_failures` vs `infrastructure_failures`, but cannot isolate app code vs env bugs within failed assertions.

Evidence:
- backend/apps/intelligence/policies.py:72-90 (`NoirPolicyEngine.evaluate`)
- backend/apps/intelligence/reporting.py:67-84 (`build_decision_explanation`)
- backend/apps/campaigns/reporting.py:132-135
- backend/apps/projects/chaos_reporting.py:215-260,340-360
- cli/cmd/regression.go:236-256

Execution flow:
Pytest exit code `1` with `'Noir expectation mismatch'` maps to `failed` (assertion failure); other non-zero exits map to `error` (execution/infra error). `NoirPolicyEngine` handles them with separate policy rules.

Runtime verification:
Passed in `intelligence/tests.py`, `campaigns/tests.py`, `regression_test.go`.

Limitations:
`intelligence/reporting.py:76` explicitly states evidence is insufficient to isolate application code vs environment state when an assertion fails.

Missing components:
Automated environment-vs-code fault localization (`Noir-Diagnose`).

Dependencies:
`NoirPolicyEngine`, `parseJUnitOutcome`, `CampaignReport`.

Recommended next action:
Correlate assertion failures with `AnomalyDetector` infra signals to classify infra-induced assertion failures.

### B17 — Failure categorization

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Categorizes chaos findings (`F-*`), anomaly types (`latency_spike`, `error_rate_drift`, `timeout_surge`, `memory_leak`, `slow_recovery`), and Noir Lab `failure_class`, but lacks a general classifier for real regression test failures.

Evidence:
- backend/apps/projects/chaos_reporting.py:329-715
- backend/apps/ml_models/detect_pipeline.py:349-373
- backend/apps/lab/models.py:39 (`LabExperimentRun.failure_class`)

Execution flow:
Rule-based thresholds assign `anomaly_type` in `AnomalyDetector` and `F-*` codes in `FindingDetector`; Lab runs record ground-truth `failure_class`.

Runtime verification:
Passed in `test_report_engine.py`, `ml_models/tests.py`, `lab/tests.py`.

Limitations:
No ML classifier (`Noir-Diagnose`) predicts failure categories from runtime logs/telemetry.

Missing components:
Supervised multi-class failure classifier (`Noir-Diagnose`).

Dependencies:
`FindingDetector`, `AnomalyDetector`, `LabExperimentRun`.

Recommended next action:
Train a multi-class failure classifier using `LabDatasetVersion` `failure_class` labels.

### B18 — Automated root-cause investigation

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Deterministic rule-based intelligence

Description:
Limited to rule-based `RootCauseIndicator` on completed `FaultInjection` reports; no automated multi-step investigation workflow executes follow-up diagnostic probes.

Evidence:
- backend/apps/projects/chaos_reporting.py:717-779 (`RootCauseIndicator`)
- backend/apps/intelligence/contracts.py:48-50 (`RUN_DIAGNOSTIC_TEST` gated off)

Execution flow:
Maps finding combinations (`F-CONN-DROP` + `container_stop`, `F-LAT-SPIKE` + `cpu_stress`, etc.) to root-cause notes.

Runtime verification:
Passed in `test_report_engine.py`.

Limitations:
Does not dispatch diagnostic follow-up experiments or isolate multi-service root causes automatically.

Missing components:
Autonomous investigation loop (`RUN_DIAGNOSTIC_TEST`) and `Noir-Diagnose`.

Dependencies:
`chaos_reporting.py`, `apps.campaigns`.

Recommended next action:
Implement diagnostic campaign follow-up items triggered on anomaly/failure.

### B19 — Correlation between telemetry, fault configuration and failure

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (rule-based + ML)

Description:
Correlates fault config with outcomes in `chaos_reporting.py` (`CONFIGURED_IMPAIRMENT_VS_OBSERVED_IMPACT`), `NoirPredict` (`fault_type`, `fault_intensity`, telemetry -> `next_attempt_failure`), and `breakpoint_campaign.py`, **but** `DeterministicExecutionController` passes an empty `TelemetrySnapshot()`.

Evidence:
- backend/apps/projects/chaos_reporting.py:395-450
- backend/apps/ml_models/predict_pipeline.py:26-51
- backend/apps/intelligence/controller.py:83-84 (`telemetry = TelemetrySnapshot()`)
- backend/apps/campaigns/coordinator.py:849-915

Execution flow:
Campaign coordinator extracts `TemporalFeatureExtractor` + attempt metrics into `AnomalyDetector` and `AdaptiveDecisionArbiter`; Phase 7 `LoopReview` ignores telemetry.

Runtime verification:
Passed in `ml_models/tests.py`, `campaigns/tests.py`, `test_report_engine.py`.

Limitations:
`DeterministicExecutionController` does not load `ExecutionTelemetrySummary` for `TestRun`.

Missing components:
Wire `ExecutionTelemetrySummary` into `DeterministicExecutionController._build_observation`.

Dependencies:
`apps.telemetry`, `apps.ml_models`, `apps.campaigns`.

Recommended next action:
Populate `TelemetrySnapshot` in `DeterministicExecutionController` from `ExecutionTelemetrySummary`.

### B20 — Automated reliability report generation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Automatically generates single-fault chaos reports, cross-experiment collective reports, and structured `CampaignReport` summaries.

Evidence:
- backend/apps/projects/chaos_reporting.py:898-1683
- backend/apps/campaigns/reporting.py:12-177 (`generate_campaign_report`)
- frontend/src/pages/ChaosExperimentReportPage.tsx
- frontend/src/pages/ChaosCollectiveReportPage.tsx

Execution flow:
Triggered on `GET .../faults/<id>/report/`, `GET .../chaos/collective-report/`, and automatically when a `TestingCampaign` reaches terminal state.

Runtime verification:
Passed in `test_report_engine.py` and `campaigns/tests.py`.

Limitations:
`CampaignReport` hardcodes `engine_mode='deterministic_local_policy'` and `ml_model_available=False` even when an ML `AdaptivePolicy` was active.

Missing components:
Dynamic `engine_mode` / `ml_model_available` reflection in `campaigns/reporting.py:122-123`.

Dependencies:
`FaultInjection`, `TestingCampaign`, `chaos_reporting.py`.

Recommended next action:
Populate `CampaignReport` `engine_mode` and `ml_model_available` from actual `AdaptiveDecisionRecord`s.

### B21 — Actionable reliability improvement recommendations

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Produces prioritized remediation recommendations in chaos reports and deterministic next-experiment proposals in `ExperimentRecommendationsView`.

Evidence:
- backend/apps/projects/chaos_reporting.py:782-895 (`RecommendationEngine`)
- backend/apps/projects/experiment_recommendations.py:113-154
- backend/apps/intelligence/templates.py:298-368 (`recommend_chaos_experiments`)
- backend/apps/projects/test_ai_recommendations.py (2 tests)

Execution flow:
`RecommendationEngine` attaches concrete remediation actions per finding/root cause; `ExperimentRecommendationsView` ranks untested or failed fault types.

Runtime verification:
Passed in `test_report_engine.py` and `test_ai_recommendations.py`.

Limitations:
Recommendations are rule-based templates (`ml_model_available=False`); never auto-apply remediations or auto-queue faults.

Missing components:
Cost/impact ranking trained on historical remediation outcomes.

Dependencies:
`FaultInjection`, `chaos_reporting.py`, `templates.py`.

Recommended next action:
Link experiment recommendations directly to campaign/fault creation forms.

### Category C — AI execution loop

### C01 — AI-assisted regression execution loop

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (deterministic policy + ML in campaigns)

Description:
Exists in two split forms: (1) `noir regression --adaptive/--ai-loop` (`LoopReview` + `NoirPolicyEngine`) runs a strictly fixed-budget deterministic loop (`model_available=False`), while (2) `TestingCampaign` (`coordinator.py` + `AdaptiveDecisionArbiter`) supports `STATISTICAL_ADAPTIVE` and `ML_ADAPTIVE` loops.

Evidence:
- cli/cmd/regression.go:100-190,390-453
- backend/apps/projects/loop_review.py:23-56
- backend/apps/intelligence/controller.py:38-240
- backend/apps/campaigns/coordinator.py:849-923
- backend/apps/ml_models/adaptive_engine.py:15-212

Execution flow:
`noir regression --ai-loop N` executes up to `N` attempts polling `LoopReview` after each run; `TestingCampaign` dispatches attempts to runners and invokes `AdaptiveDecisionArbiter`.

Runtime verification:
Passed in `cli/cmd/regression_test.go`, `intelligence/tests.py`, `campaigns/tests.py`, `ml_models/tests.py`.

Limitations:
Phase 7 `--ai-loop` is NOT connected to ML (`model_available=False`), and `CampaignCreateSerializer` omits `execution_mode`/`adaptive_policy`/`pinned_model` so ML campaigns cannot be configured via REST API or CLI.

Missing components:
Unify `DeterministicExecutionController` with `AdaptiveDecisionArbiter`, and expose `adaptive_policy` in `CampaignCreateSerializer`.

Dependencies:
`NoirPolicyEngine`, `AdaptiveDecisionArbiter`, `CampaignOrchestrator`.

Recommended next action:
Expose `adaptive_policy_id` and `execution_mode` in `CampaignCreateSerializer` and wire `NoirPredictPredictor` into `LoopReview`.

### C02 — Repeated execution of approved regression tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Both `noir regression --adaptive N` (`1..20`) and `noir campaign` (`max_attempts_per_test` `1..20`, `max_total_attempts` `1..100`) repeatedly execute SHA-256-verified approved regression tests.

Evidence:
- cli/cmd/regression.go:115-185
- cli/cmd/campaign.go:104-304
- backend/apps/campaigns/coordinator.py:450-1048

Execution flow:
Runs approved pytest file in a loop with unique `series`/`attempt` or `ExecutionAttempt` leases until stopping condition.

Runtime verification:
Passed in `regression_test.go`, `campaign_test.go`, `campaigns/tests.py`.

Limitations:
Host execution without container isolation.

Missing components:
Container sandbox for repeated test runs.

Dependencies:
`ApprovedRegressionTest`, `pytest`.

Recommended next action:
Add optional container isolation for repeated test execution.

### C03 — Automatic repeat-or-stop decisions

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Hybrid (deterministic policy + ML/statistical arbiter)

Description:
`NoirPolicyEngine.evaluate()` and `AdaptiveDecisionArbiter.decide()` automatically emit `CONTINUE` or `STOP_*` actions after every attempt.

Evidence:
- backend/apps/intelligence/policies.py:16-166 (`NoirPolicyEngine`)
- backend/apps/ml_models/adaptive_engine.py:15-212 (`AdaptiveDecisionArbiter`)

Execution flow:
Evaluates outcome, budget, safety, cancellation, and (in `AdaptiveDecisionArbiter`) statistical or ML risk thresholds to return `final_action`.

Runtime verification:
Passed in `intelligence/tests.py`, `ml_models/tests.py`, `campaigns/tests.py`.

Limitations:
`NoirPolicyEngine` (`noir regression`) never stops early on passing attempts; only `AdaptiveDecisionArbiter` (`campaigns`) can emit `STOP_SUFFICIENT_EVIDENCE`.

Missing components:
Wire `AdaptiveDecisionArbiter` into `noir regression`.

Dependencies:
`ExecutionDecision`, `AdaptiveDecisionRecord`.

Recommended next action:
Allow `noir regression` to optionally select a project `AdaptivePolicy`.

### C04 — Minimum observation requirements

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Statistical prediction

Description:
`AdaptivePolicy.min_attempts_before_early_stop` (default `3`) and `evaluate_statistical_evidence` enforce minimum consecutive passes before `STOP_SUFFICIENT_EVIDENCE`; `NoirPolicyEngine` has no early stop so minimum equals full budget.

Evidence:
- backend/apps/ml_models/models.py:194 (`min_attempts_before_early_stop`)
- backend/apps/ml_models/adaptive_engine.py:106-114,132
- backend/apps/ml_models/statistical_evidence.py:48-70

Execution flow:
Early stopping is blocked until `attempt_number >= min_attempts_before_early_stop` and `consecutive_passes >= min_attempts`.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
Not enforced in `noir regression --ai-loop` (Phase 7 fixed budget).

Missing components:
Minimum-observation enforcement for `noir regression` when adaptive mode is enabled.

Dependencies:
`AdaptivePolicy`, `statistical_evidence.py`.

Recommended next action:
Retain minimum attempt floors >= 2–3 in all adaptive policies.

### C05 — Configurable maximum attempt limits

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`noir regression --adaptive <1..20>` and `TestingCampaign` (`max_attempts_per_test` `1..20`, `max_total_attempts` `1..100`) enforce configurable attempt caps.

Evidence:
- cli/cmd/regression.go:390-396
- backend/apps/intelligence/policies.py:13,54 (`MAX_APPROVED_BUDGET = 20`)
- backend/apps/campaigns/serializers.py:22,41-42

Execution flow:
CLI, serializer, and `NoirPolicyEngine` reject budgets outside `[1, 20]` per test.

Runtime verification:
Passed in `regression_test.go`, `intelligence/tests.py`, `campaigns/tests.py`.

Limitations:
`RegressionPilotView.record()` itself accepts `attempt` up to `10000` when called directly without `LoopReview`.

Missing components:
Align `RegressionPilotView.record` upper bound or policy check.

Dependencies:
`NoirPolicyEngine`, `ExecutionBudgetManager`.

Recommended next action:
Enforce per-series budget caps inside `RegressionPilotView.record` too.

### C06 — Immediate stop on assertion failure

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Both `NoirPolicyEngine` and `AdaptiveDecisionArbiter` assign `STOP_FAILURE` immediately on `execution_outcome == 'failed'`, overriding any ML recommendation.

Evidence:
- backend/apps/intelligence/policies.py:85-92
- backend/apps/ml_models/adaptive_engine.py:54-56
- cli/cmd/regression_test.go (`TestAdaptiveLoopStopsOnAssertionFailureAfterPass`)

Execution flow:
Hard stop rule executes before budget or ML checks; CLI and campaign coordinator halt immediately.

Runtime verification:
Passed in `intelligence/tests.py`, `ml_models/tests.py`, and `regression_test.go`.

Limitations:
None.

Missing components:
None.

Dependencies:
`NoirPolicyEngine`, `AdaptiveDecisionArbiter`.

Recommended next action:
Keep assertion-failure precedence invariant across future policy modes.

### C07 — Immediate stop on execution error

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Both engines immediately emit `STOP_EXECUTION_ERROR` on non-`passed`/`failed` outcomes (`error`, `skipped`), halting the loop.

Evidence:
- backend/apps/intelligence/policies.py:72-84
- backend/apps/ml_models/adaptive_engine.py:57-59
- cli/cmd/regression_test.go (`TestAdaptiveLoopStopsOnRunnerError`)

Execution flow:
Runner/fixture error stops adaptive repetition; in `TestingCampaign`, transient infra errors can optionally trigger bounded `max_infra_retries` (`budget.py:124-137`) before stopping.

Runtime verification:
Passed in `intelligence/tests.py` and `regression_test.go`.

Limitations:
None.

Missing components:
None.

Dependencies:
`NoirPolicyEngine`, `ExecutionBudgetManager`.

Recommended next action:
Keep execution-error distinction explicit in reports.

### C08 — Continue testing when failure risk is elevated

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (ML + statistical + rule-based)

Description:
In `AdaptiveDecisionArbiter` (`ML_ADAPTIVE` / `STATISTICAL_ADAPTIVE`), elevated predicted failure probability (`> max_acceptable_failure_risk` or `p_remaining > threshold`) or `anomaly_severity >= 0.75` keeps `CONTINUE` instead of stopping early. Disconnected from `noir regression --ai-loop`.

Evidence:
- backend/apps/ml_models/adaptive_engine.py:92-158
- backend/apps/intelligence/policies.py:37-40 (`STOP_SUFFICIENT_EVIDENCE` gated off in Phase 7)

Execution flow:
`AdaptiveDecisionArbiter` evaluates `p_immediate <= max_acceptable_failure_risk` (default `0.08`) and `p_remaining <= remaining_budget_risk_threshold` (default `0.20`); if exceeded, recommends `CONTINUE`.

Runtime verification:
Passed in `ml_models/tests.py` (`test_phase13_adaptive_simulation_and_arbitration`).

Limitations:
Not active in `noir regression --ai-loop` (`LoopReview`) and cannot be attached to new campaigns via `CampaignCreateSerializer`.

Missing components:
API/CLI wiring to attach `AdaptivePolicy` on campaign creation and `LoopReview` integration.

Dependencies:
`AdaptiveDecisionArbiter`, `NoirPredictPredictor`, `AnomalyDetector`.

Recommended next action:
Expose `adaptive_policy_id` in `CampaignCreateSerializer`.

### C09 — Continue testing when observations are insufficient

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Hybrid (rule-based + statistical)

Description:
`AdaptiveDecisionArbiter` blocks early stopping (`CONTINUE`) when `attempt_number < min_attempts_before_early_stop`, when `StatisticalEvidence` sample size is insufficient, or when `Noir-Predict` returns `MODEL_UNAVAILABLE`; `NoirPolicyEngine` always continues until budget exhaustion.

Evidence:
- backend/apps/ml_models/adaptive_engine.py:72-144
- backend/apps/ml_models/statistical_evidence.py:48-70
- backend/apps/intelligence/policies.py:93-112

Execution flow:
Insufficient data never triggers premature `STOP_SUFFICIENT_EVIDENCE`; policy defaults safely to `CONTINUE` within budget.

Runtime verification:
Passed in `ml_models/tests.py` and `intelligence/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`AdaptiveDecisionArbiter`, `NoirPolicyEngine`.

Recommended next action:
Preserve conservative default-to-`CONTINUE` behavior.

### C10 — Stop testing when risk is sufficiently low

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (ML + statistical)

Description:
Implemented in `AdaptiveDecisionArbiter` (`STATISTICAL_ADAPTIVE` alpha-spending bound and `ML_ADAPTIVE` calibrated probability thresholds) and executed in `CampaignOrchestrator.submit_attempt_result`, but gated off in `NoirPolicyEngine` (`noir regression --ai-loop`) and unreachable via `CampaignCreateSerializer`.

Evidence:
- backend/apps/ml_models/adaptive_engine.py:72-174
- backend/apps/campaigns/coordinator.py:914-922
- backend/apps/intelligence/policies.py:37-40

Execution flow:
When `rollout_stage` is `NON_CRITICAL_SUITES` or `APPROVED_OPERATIONAL`, `failures_observed == 0`, `anomaly_severity < 0.75`, and risk bounds hold, emits `STOP_SUFFICIENT_EVIDENCE` and marks `CampaignTestItem` `PASSED`.

Runtime verification:
Passed in `ml_models/tests.py` (offline simulation) and stored in `dev.sqlite3` (`AdaptiveSimulationResult`).

Limitations:
Disconnected from `noir regression --ai-loop` (`LoopReview`) and `CampaignCreateSerializer` omits `adaptive_policy`/`execution_mode`.

Missing components:
API/CLI wiring to enable `STATISTICAL_ADAPTIVE` or `ML_ADAPTIVE` policies on user-created campaigns and `noir regression`.

Dependencies:
`AdaptivePolicy`, `NoirPredictPredictor`, `CampaignOrchestrator`.

Recommended next action:
Add `adaptive_policy_id` and `execution_mode` to `CampaignCreateSerializer` and CLI `campaign create`.

### C11 — Structured decision explanations

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
`ExecutionDecision.explanation` (`DecisionExplanation`) and `AdaptiveDecisionRecord.explanation` record structured reasons, triggered rules, observed facts, uncertainties, and risk numbers.

Evidence:
- backend/apps/intelligence/reporting.py:16-146
- backend/apps/ml_models/adaptive_engine.py:175-205
- backend/apps/ml_models/models.py:240-250

Execution flow:
Every decision constructs a JSON explanation dictionary before persisting.

Runtime verification:
Passed in `intelligence/tests.py` and `ml_models/tests.py`.

Limitations:
Two separate explanation structures exist (`DecisionExplanation` vs `AdaptiveDecisionRecord.explanation`).

Missing components:
Unified explanation schema across Phase 7 and Phase 13.

Dependencies:
`DecisionExplanation`, `AdaptiveDecisionRecord`.

Recommended next action:
Include `AdaptiveDecisionRecord` top feature contributions inside `CampaignReport`.

### C12 — Execution decision history

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Persists every decision in `intelligence_executiondecision` and `ml_models_adaptivedecisionrecord`, exposed via `GET .../intelligence/decisions/` and `GET .../ml/policies/`.

Evidence:
- backend/apps/intelligence/models.py:9-94
- backend/apps/intelligence/views.py:42-47 (`IntelligenceDecisionListView`)
- backend/apps/ml_models/views.py:292-308 (`AdaptivePoliciesView`)

Execution flow:
Decision records are saved per run/attempt and queried by project.

Runtime verification:
Passed in `intelligence/tests.py` and `ml_models/tests.py` (`dev.sqlite3` contains 4 `ExecutionDecision` and 16 `AdaptiveDecisionRecord` rows).

Limitations:
Frontend `IntelligenceStatusPanel` only displays the top 5 decisions from `/status/` (`intelligence/views.py:34`).

Missing components:
Paginated decision history view in frontend.

Dependencies:
`ExecutionDecision`, `AdaptiveDecisionRecord`.

Recommended next action:
Add paginated decision history table or filter in `ProjectAnalyticsPage`.

### C13 — Deterministic policy-based execution

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
`NoirPolicyEngine` provides strictly deterministic, reproducible, priority-ordered policy execution.

Evidence:
- backend/apps/intelligence/policies.py:16-166
- backend/apps/intelligence/tests.py:1-200

Execution flow:
Evaluates `ExecutionObservation` with deterministic precedence (`STOP_UNSAFE > STOP_CANCELLED > STOP_EXECUTION_ERROR > STOP_FAILURE > STOP_BUDGET_EXHAUSTED > CONTINUE`).

Runtime verification:
Passed in `intelligence/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`NoirPolicyEngine`, `DeterministicExecutionController`.

Recommended next action:
Keep as the authoritative safety layer under all adaptive modes.

### C14 — ML-assisted execution decisions

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (Classical ML + deterministic safety)

Description:
`AdaptiveDecisionArbiter` uses `NoirPredictPredictor` (`LogisticRegression`) in `ML_ADAPTIVE` and `SHADOW` modes during `TestingCampaign` execution, **but** it is not wired into `noir regression --ai-loop` and `CampaignCreateSerializer` omits `adaptive_policy`/`execution_mode`.

Evidence:
- backend/apps/ml_models/adaptive_engine.py:115-174
- backend/apps/campaigns/coordinator.py:883-923
- backend/apps/campaigns/serializers.py:27-53 (missing `execution_mode`/`adaptive_policy`)

Execution flow:
When a `TestingCampaign` has `adaptive_policy` set in DB, `submit_attempt_result` invokes `AdaptiveDecisionArbiter`, which calls `NoirPredictPredictor.predict()`.

Runtime verification:
Passed in `ml_models/tests.py`; `dev.sqlite3` shows `TestingCampaign #1` with `adaptive_policy_id=1` (`ML_ADAPTIVE`).

Limitations:
Cannot be selected by normal users via `POST /campaigns/` or `noir campaign create --mode` because `CampaignCreateSerializer` discards `execution_mode` and omits `adaptive_policy`.

Missing components:
Add `execution_mode`, `adaptive_policy_id`, and `pinned_model_id` to `CampaignCreateSerializer` and UI.

Dependencies:
`NoirPredictPredictor`, `AdaptiveDecisionArbiter`, `CampaignOrchestrator`.

Recommended next action:
Fix `CampaignCreateSerializer` and wire `CampaignWorkspace.tsx` policy selector.

### C15 — Rule-based fallback when ML inference is unavailable

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Both `DeterministicExecutionController` (catches provider errors, intercepts invalid predictions, falls back to `DeterministicUnavailableProvider`) and `AdaptiveDecisionArbiter` (falls back to `CONTINUE` when model unavailable, aged, unvalidated, or drifted) enforce safe deterministic fallback.

Evidence:
- backend/apps/intelligence/controller.py:124-160
- backend/apps/ml_models/adaptive_engine.py:116-148
- backend/apps/campaigns/coordinator.py:743-745,923-924

Execution flow:
Any `MODEL_UNAVAILABLE`, `MODEL_UNVALIDATED`, schema mismatch, or exception triggers deterministic fixed-budget continuation (`CONTINUE`) or hard-stop rules.

Runtime verification:
Passed in `intelligence/tests.py` (`test_invalid_ml_response_is_intercepted_safely`) and `campaigns/tests.py` (`Controller fallback`).

Limitations:
None.

Missing components:
None.

Dependencies:
`NoirPolicyEngine`, `AdaptiveDecisionArbiter`.

Recommended next action:
Preserve non-fatal fallback guarantees.

### C16 — Human-configurable execution policy

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`POST /api/project/<id>/ml/policies/` creates `AdaptivePolicy` with configurable `mode`, `rollout_stage`, `approved_environments`, `confidence_level`, `max_acceptable_failure_risk`, `remaining_budget_risk_threshold`, `min_attempts_before_early_stop`, and `active_model_id`, **but** there is no frontend creation form, no CLI create/update command, and no `PATCH` endpoint.

Evidence:
- backend/apps/ml_models/views.py:328-350 (`AdaptivePoliciesView.post`)
- backend/apps/ml_models/models.py:175-207 (`AdaptivePolicy`)
- frontend/src/components/ModelRegistryWorkspace.tsx (read-only list of policies)

Execution flow:
API allows creating policies via JSON POST; `ModelRegistryWorkspace` displays them; `noir policy inspect` lists them.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
No frontend UI or CLI command to create/edit/attach `AdaptivePolicy` to a campaign.

Missing components:
`PATCH /ml/policies/<id>/`, CLI `noir policy create/update`, and frontend policy config UI.

Dependencies:
`AdaptivePolicy`, `AdaptivePoliciesView`.

Recommended next action:
Add policy edit/attach controls to `ModelRegistryWorkspace.tsx` and `CampaignWorkspace.tsx`.

### C17 — Execution budget enforcement

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Enforces `MAX_APPROVED_BUDGET=20` in `NoirPolicyEngine` and atomic `select_for_update()` attempt, duration, concurrency, and infra-retry reservations in `ExecutionBudgetManager`.

Evidence:
- backend/apps/intelligence/policies.py:54-60
- backend/apps/campaigns/budget.py:28-176 (`ExecutionBudgetManager`)
- backend/apps/campaigns/tests.py

Execution flow:
`ExecutionBudgetManager.reserve_attempt` locks campaign & test item rows atomically, checks remaining attempts and wall-clock `deadline_at`, and rejects over-budget dispatch.

Runtime verification:
Passed in `intelligence/tests.py` and `campaigns/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`ExecutionBudgetManager`, `NoirPolicyEngine`.

Recommended next action:
Maintain atomic DB row locking on Postgres in production.

### C18 — Integration with the Go CLI

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Integrated in `noir regression --adaptive/--ai-loop` (for Phase 7 `LoopReview`) and `noir campaign create/run/status/pause/resume/cancel/report` (for `TestingCampaign`), though `noir campaign create --mode` is silently dropped by backend serializer.

Evidence:
- cli/cmd/regression.go:100-300
- cli/cmd/campaign.go:104-475
- cli/cmd/regression_test.go
- cli/cmd/campaign_test.go

Execution flow:
CLI handles loop polling, cancellation signal forwarding, JUnit parsing, telemetry ingestion, and exit codes.

Runtime verification:
Passed in `make -C cli test`.

Limitations:
`noir campaign create --mode` is ignored by `CampaignCreateSerializer`; `noir regression` uses Phase 7 fixed-budget only.

Missing components:
Fix `CampaignCreateSerializer` to honor `execution_mode` and add `--policy-id` flag.

Dependencies:
`cli/internal/api`, `LoopReview`, `CampaignOrchestrator`.

Recommended next action:
Fix `CampaignCreateSerializer` and add `campaign_test.go` check for `--mode`.

### C19 — Integration with the backend

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Hybrid (deterministic + ML)

Description:
Backend persists runs, `ExecutionDecision`, `AdaptiveDecisionRecord`, `ExecutionAttempt`, and `CampaignReport` across `apps.projects`, `apps.intelligence`, `apps.campaigns`, and `apps.ml_models`.

Evidence:
- backend/apps/projects/loop_review.py:23-56
- backend/apps/intelligence/controller.py:38-240
- backend/apps/campaigns/coordinator.py:736-925

Execution flow:
Backend APIs drive both single-test pilot reviews and multi-test campaign execution state machines.

Runtime verification:
Passed in `manage.py test apps`.

Limitations:
Two parallel execution-loop engines (`intelligence.controller` vs `ml_models.adaptive_engine`) are not bridged.

Missing components:
Bridge `DeterministicExecutionController` to `ml_models` when project policy/model is active.

Dependencies:
Django ORM, `apps.intelligence`, `apps.campaigns`, `apps.ml_models`.

Recommended next action:
Unify controller/arbiter invocation path.

### C20 — Visualization of repeated execution results

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`CampaignWorkspace.tsx`, `RegressionPilot.tsx`, `IntelligenceStatusPanel.tsx`, `ModelRegistryWorkspace.tsx`, and `TestHistoryAnalytics.tsx` display attempt lists, decisions, and run trends, **but** no dedicated per-series adaptive stopping trajectory chart or `RegressionPilot` attempt-trend graph exists.

Evidence:
- frontend/src/components/CampaignWorkspace.tsx:480-662
- frontend/src/components/RegressionPilot.tsx:160-198
- frontend/src/components/ModelRegistryWorkspace.tsx:240-290
- frontend/src/components/TestHistoryAnalytics.tsx:1-458

Execution flow:
Components render tabular attempt histories, decision badges, and overall test-run charts.

Runtime verification:
TypeScript lint passed; not runtime-tested in browser.

Limitations:
No interactive visualization of `p_immediate_failure` / `p_remaining_budget_failure` across repeated attempts of a series.

Missing components:
Risk-trajectory chart over attempt numbers `1..N`.

Dependencies:
Recharts, `TestHistoryAnalytics.tsx`, `CampaignWorkspace.tsx`.

Recommended next action:
Add a Recharts risk/latency progression chart per campaign test item.

### Category D — Noir-Predict: Failure probability prediction

### D01 — A genuine custom failure prediction model

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`NoirPredictTrainer` trains a genuine `scikit-learn` `LogisticRegression` model with custom `NoirPredictVectorizer` and `PlattCalibrator` on structured Noir Lab telemetry.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:1-515 (`NoirPredictTrainer`, `NoirPredictVectorizer`, `NoirPredictPredictor`)
- backend/apps/ml_models/tests.py:185-292 (`test_phase11_noir_predict_training_calibration_promotion_and_drift`)

Execution flow:
Fits `LogisticRegression(C=c_val, max_iter=1000, random_state=42)` on `train` split, tunes `C` on `validation` Brier score, calibrates on `calibration` split, and evaluates on untouched `test` and `unseen_variant` splits.

Runtime verification:
Passed in `ml_models/tests.py` (`dev.sqlite3` contains 3 trained `Noir-Predict` models: `v1` & `v2` `VALIDATION_FAILED`, `v3` `ACTIVE` champion).

Limitations:
Trained solely on synthetic Noir Lab datasets (`dormcare-lab-ds*`), not real production application failures.

Missing components:
Real-world multi-project training telemetry and real-app validation.

Dependencies:
`scikit-learn==1.9.1`, `numpy==2.5.5`, `LabDatasetVersion`.

Recommended next action:
Collect real execution telemetry sequences via `TelemetryDatasetExport` and validate out-of-lab generalization.

### D02 — Prediction of the probability that the next execution will fail

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Predicts binary target `labels['next_attempt_failure']` (`0` or `1`) as a calibrated probability in `(0, 1)`.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:183,468-505
- backend/apps/lab/runner.py:379-388 (`next_attempt_failure_label`)
- POST `/api/project/<id>/ml/models/predict/`

Execution flow:
`NoirPredictPredictor.predict()` computes raw sigmoid probability and transforms it through `PlattCalibrator`, returning `predicted_failure_probability` and `calibrated_probability`.

Runtime verification:
Passed in `ml_models/tests.py`; `RegisteredModel #6` (`dormcare-predict v3`) in `dev.sqlite3` achieves `0.000412` test Brier score on `dormcare-lab-ds-v3`.

Limitations:
Because `LabDatasetVersion` records come from deterministic/synthetic shop variants, separability on `ds-v3` (`roc_auc=1.0`, `brier=0.000412`) reflects Lab behavior rather than noisy real-world codebases.

Missing components:
Real-world next-attempt failure evaluation.

Dependencies:
`NoirPredictPredictor`, `PlattCalibrator`.

Recommended next action:
Evaluate calibration on real `RegressionExecution` / `TestingCampaign` attempt sequences.

### D03 — Logistic regression or another implemented ML algorithm

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Implements L2-regularized `sklearn.linear_model.LogisticRegression` with validation sweep over `C in (0.1, 0.5, 1.0, 2.0, 5.0)`.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:9,196,227-236
- backend/requirements.txt:20 (`scikit-learn==1.9.1`)

Execution flow:
Iterates candidate `C` values, fits `LogisticRegression`, picks lowest validation Brier score, and exports weights to pure JSON.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
Only `LogisticRegression` is implemented (no tree/gradient-boosted models for non-linear interactions).

Missing components:
Optional non-linear classifier comparison (e.g., RandomForest/HistGradientBoosting) if real data is non-linear.

Dependencies:
`scikit-learn`.

Recommended next action:
Keep interpretable `LogisticRegression` baseline and benchmark against tree models once real datasets grow.

### D04 — Historical execution outcome features

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Uses prior outcome features (`prior_comparable_outcomes_count`, `prior_comparable_failures_count`, `recent_failure_frequency`, `consecutive_successes`, `error_rate_trend`) computed strictly prior to `prediction_timestamp`.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:27-39
- backend/apps/telemetry/features.py:34-159 (`TemporalFeatureExtractor`)

Execution flow:
`TemporalFeatureExtractor.extract()` queries `ExecutionTelemetrySummary` with `created_at__lt=prediction_timestamp` and computes rolling counts and streaks.

Runtime verification:
Passed in `telemetry/tests.py` and `ml_models/tests.py`.

Limitations:
Does not include current execution outcome directly; relies on prior sequence history.

Missing components:
None.

Dependencies:
`TemporalFeatureExtractor`, `ExecutionTelemetrySummary`.

Recommended next action:
Ensure `RegressionPilotView` also feeds `TemporalFeatureExtractor`.

### D05 — Execution duration features

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Includes `avg_execution_duration_ms`, `latency_variation_ms`, `baseline_latency_deviation_ms`, `recent_timeout_frequency`, `current_mean_latency_ms`, and `recovery_duration_s`.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:31-45
- backend/apps/telemetry/features.py:90-149
- backend/apps/lab/runner.py:342-349

Execution flow:
`TemporalFeatureExtractor` aggregates prior run `duration_ms` and latency percentiles; `NoirPredictVectorizer` imputes and scales them.

Runtime verification:
Passed in `telemetry/tests.py` and `ml_models/tests.py`.

Limitations:
When `campaigns/coordinator.py:861-868` calls `NoirPredictPredictor`, it populates `current_mean_latency_ms` if provided in `measurements` but leaves `current_timeout_count` and `current_throughput_rps` unset.

Missing components:
Populate full current-run duration/timeout features in `coordinator.py`.

Dependencies:
`ExecutionTelemetrySummary`, `TemporalFeatureExtractor`.

Recommended next action:
Pass `timeout_count` and `throughput_rps` in `coordinator.py` `feat_dict`.

### D06 — Retry history features

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No retry count or retry sequence features (e.g., `infra_retry_number`, `retry_count`) are included in `NUMERIC_FEATURES` or `CATEGORICAL_FEATURES`; only `attempt_number` and `consecutive_successes` are modeled.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:26-51 (`NUMERIC_FEATURES` has 19 entries, no retry feature)
- backend/apps/telemetry/features.py:135-149

Execution flow:
Inspected `NUMERIC_FEATURES` and `TemporalFeatureExtractor`; `retry_count` / `infra_retry_number` are absent.

Runtime verification:
Confirmed by static inspection of `predict_pipeline.py` and `telemetry/features.py`.

Limitations:
Cannot distinguish flaky failures rescued by infra retries vs clean attempts.

Missing components:
Extract `prior_infra_retries` and `current_retry_count` into `TemporalFeatureExtractor` and `NUMERIC_FEATURES`.

Dependencies:
`ExecutionAttempt.infra_retry_number`, `TemporalFeatureExtractor`.

Recommended next action:
Add retry history features in feature schema `v1.1.0`.

### D07 — Fault configuration features

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Uses `fault_intensity` (numeric) and `fault_type` (one-hot categorical) in both training and inference.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:39,49
- backend/apps/telemetry/features.py:148
- backend/apps/lab/runner.py:342-349

Execution flow:
`NoirPredictVectorizer` scales `fault_intensity` and one-hot encodes `fault_type` with `__unknown__` fallback.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
Only captures scalar `fault_intensity` and `fault_type`; multi-parameter configs (e.g., `jitter_ms` + `latency_ms` or simultaneous faults) are collapsed.

Missing components:
Multi-parameter and multi-fault configuration vectorization.

Dependencies:
`FaultInjection`, `LabExperimentRun`.

Recommended next action:
Add structured parameter features (e.g., `fault_duration_s`, `jitter_ms`) in future schema versions.

### D08 — Environment and telemetry features

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Uses resource/HTTP telemetry (`memory_growth_mb`, `cpu_utilization_variation`, `current_mean_latency_ms`, `current_error_rate_percent`, `current_timeout_count`, `current_throughput_rps`, `target_memory_mb`, `workload_profile`), **but** deployment `environment` (`dev`/`staging`/`prod`) is only used as a query/gating filter, not as a model feature.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:26-51
- backend/apps/telemetry/features.py:90-149

Execution flow:
Extracts HTTP and resource telemetry metrics from `ExecutionTelemetrySummary` and `LabExperimentRun`.

Runtime verification:
Passed in `ml_models/tests.py` and `telemetry/tests.py`.

Limitations:
`environment` is not encoded into features, and `cpu_utilization_variation` is frequently missing (`None`, imputed) when runner/target CPU is unavailable.

Missing components:
Optional environment categorical feature and real target CPU/memory collectors.

Dependencies:
`ExecutionTelemetrySummary`, `TemporalFeatureExtractor`.

Recommended next action:
Ensure target container CPU/memory telemetry is collected during real campaigns.

### D09 — Commit or application version features

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No commit SHA, code-churn, changed-file count, or application version features are extracted or fed to `Noir-Predict`.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:26-51
- backend/apps/telemetry/features.py:135-149
- backend/apps/lab/dataset_builder.py:25 (`test_id` explicitly forbidden as leaky)

Execution flow:
Inspected `NUMERIC_FEATURES`, `CATEGORICAL_FEATURES`, and `TemporalFeatureExtractor.extract()`; `commit_sha` / `application_version` are absent.

Runtime verification:
Confirmed by static inspection.

Limitations:
Model cannot condition failure probability on whether the application version/commit changed since the previous run.

Missing components:
Commit-change indicator (`same_commit_as_prior`), changed-files count, and app version change features.

Dependencies:
`TestRun.commit`, `PullRequestTestSelection`, `TemporalFeatureExtractor`.

Recommended next action:
Add `commit_changed` / `dirty_tree` context features in `TemporalFeatureExtractor`.

### D10 — Feature preprocessing

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
`NoirPredictVectorizer` fits median imputation, mean/std standardization (`std > 1e-6`), explicit `{col}__missing` indicators, and one-hot categorical encoding with `__unknown__` fallback strictly on the training split.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:58-166 (`NoirPredictVectorizer`)

Execution flow:
`fit()` runs only on `train_recs` (`L219`); `transform()` emits a deterministic float vector matching the JSON-serialized schema.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
None in preprocessing pipeline.

Missing components:
None.

Dependencies:
`numpy`.

Recommended next action:
Keep strict train-only `fit()` discipline.

### D11 — Model training pipeline

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`NoirPredictTrainer.train_from_dataset()` validates project ownership and `leakage_check_passed`, extracts uncensored splits, fits preprocessor + logistic regression + Platt calibrator, compares 4 baselines, evaluates test & unseen-variant splits, and persists `RegisteredModel`.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:187-368 (`NoirPredictTrainer`)
- backend/apps/ml_models/views.py:116-143 (`ModelTrainView`)
- POST `/api/project/<id>/ml/models/train/`

Execution flow:
Triggered synchronously via REST API or `noir model train`; writes `RegisteredModel` and `ModelPromotionEvent`.

Runtime verification:
Passed in `ml_models/tests.py` and verified by 3 `Noir-Predict` rows in `dev.sqlite3`.

Limitations:
Synchronous HTTP execution (120s timeout); trains only from `LabDatasetVersion`, not `TelemetryDatasetExport`.

Missing components:
Async training worker and ingestion from `TelemetryDatasetExport` real-world datasets.

Dependencies:
`LabDatasetVersion`, `scikit-learn`, `registry.py`.

Recommended next action:
Support training directly from `TelemetryDatasetExport` real-project datasets.

### D12 — Model serialization and persistence

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
Serializes model coefficients, intercept, vectorizer stats, Platt calibrator params, and quantile reference stats as canonical JSON in `RegisteredModel.artifact_json` protected by SHA-256 `artifact_sha256`.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:277-291
- backend/apps/ml_models/artifacts.py:11-20 (`compute_artifact_sha256`, `verify_artifact_integrity`)
- backend/apps/ml_models/models.py:42-43

Execution flow:
Avoids insecure `pickle` deserialization; JSON artifact is hashed with SHA-256 and verified before approval, deployment, and inference.

Runtime verification:
Passed in `ml_models/tests.py` (`test_artifact_integrity_rejects_tampering`).

Limitations:
Stored inside SQL DB JSONField rather than external object storage (S3/artifact store), which works for small LR/IF models but would not scale to large models.

Missing components:
External artifact store if larger model families are added.

Dependencies:
Django DB, `hashlib`.

Recommended next action:
Keep pickle-free JSON serialization for security.

### D13 — Local CPU-based inference

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
`NoirPredictPredictor.predict()` performs pure-NumPy local CPU inference (`np.dot(vec, coef) + intercept`, sigmoid, Platt scaling) without GPU or external network calls.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:371-515 (`NoirPredictPredictor`)

Execution flow:
Loads JSON weights from `RegisteredModel.artifact_json`, verifies SHA-256, transforms feature dict, and scores in sub-millisecond CPU time.

Runtime verification:
Passed in `ml_models/tests.py` and active in `dev.sqlite3` (`RegisteredModel #6`, 16 `ShadowPredictionRecord`s).

Limitations:
Python/Django process only (Go CLI calls backend API rather than running local inference in Go).

Missing components:
Native Go inference if true offline CLI edge scoring without backend is desired.

Dependencies:
`numpy`.

Recommended next action:
Benchmark and log per-inference latency if throughput increases.

### D14 — Inference API

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`POST /api/project/<id>/ml/models/predict/` exposes `NoirPredictPredictor` with project RBAC, optional `model_id`, `environment`, and `record_shadow` flags.

Evidence:
- backend/apps/ml_models/views.py:208-221 (`ModelPredictView`)
- backend/apps/ml_models/urls.py:24
- backend/apps/ml_models/tests.py:255-265

Execution flow:
Authenticated project member sends `{features, environment, model_id?, record_shadow?}` and receives prediction JSON with top feature contributions.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
Not exposed in Go CLI (`noir model predict` does not exist) or frontend UI.

Missing components:
CLI and frontend prediction test/inspection panel.

Dependencies:
`ModelPredictView`, `NoirPredictPredictor`.

Recommended next action:
Expose `noir model predict` if operators need ad-hoc CLI scoring.

### D15 — Integration with the adaptive execution loop

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Integrated into `TestingCampaign` via `AdaptiveDecisionArbiter` (`campaigns/coordinator.py:883-923`), **but** disconnected from `noir regression --ai-loop` (`intelligence/controller.py`) and unreachable via `CampaignCreateSerializer`.

Evidence:
- backend/apps/ml_models/adaptive_engine.py:115-174
- backend/apps/campaigns/coordinator.py:883-923
- backend/apps/intelligence/controller.py:124-135 (uses `DeterministicUnavailableProvider` only)
- backend/apps/campaigns/serializers.py:27-53

Execution flow:
`coordinator.py` runs `AdaptiveDecisionArbiter` when `campaign.adaptive_policy` or `pinned_model` is attached.

Runtime verification:
Passed in `ml_models/tests.py`; `dev.sqlite3` `TestingCampaign #1` links `pinned_model_id=6` and `adaptive_policy_id=1`.

Limitations:
`CampaignCreateSerializer` omits `adaptive_policy`/`pinned_model`/`execution_mode`, preventing API/CLI users from creating ML-adaptive campaigns; `LoopReview` remains Phase-7 unavailable.

Missing components:
Wire `adaptive_policy` into `CampaignCreateSerializer` and `DeterministicExecutionController`.

Dependencies:
`AdaptiveDecisionArbiter`, `NoirPredictPredictor`.

Recommended next action:
Fix `CampaignCreateSerializer` and `DeterministicExecutionController` integration.

### D16 — Prediction confidence or uncertainty

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Reports `calibration_applied`, `top_feature_contributions`, `ece` (Expected Calibration Error), and `model_age_days`, **but** does not emit per-prediction confidence intervals or epistemic uncertainty bounds for `Noir-Predict` (unlike `statistical_evidence.py` which computes exact binomial upper risk bounds).

Evidence:
- backend/apps/ml_models/predict_pipeline.py:468-505
- backend/apps/ml_models/baselines.py:18-35 (`compute_ece`)
- backend/apps/ml_models/statistical_evidence.py:34-114

Execution flow:
Returns point estimate `calibrated_probability` and flags `calibration_applied`; no bootstrap/variance interval is computed around `calibrated_probability`.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
Point probabilities can be overconfident on out-of-distribution inputs without explicit epistemic confidence intervals.

Missing components:
Per-prediction uncertainty/confidence intervals (e.g., Laplace/bootstrap covariance or OOD distance gating).

Dependencies:
`NoirPredictPredictor`, `PlattCalibrator`.

Recommended next action:
Add predictive uncertainty intervals or distance-to-training-manifold warning on inference.

### D17 — Probability calibration

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Implements `PlattCalibrator` (1D `LogisticRegression` on logits) fitted strictly on the held-out `calibration` partition when `len >= 4` and both classes exist.

Evidence:
- backend/apps/ml_models/calibration.py:1-65 (`PlattCalibrator`)
- backend/apps/ml_models/predict_pipeline.py:240-258

Execution flow:
Fits sigmoid calibration on held-out calibration logits and records `calibration_metrics`, `ece`, and `uncalibrated_brier_score`.

Runtime verification:
Passed in `ml_models/tests.py`; verified in `dev.sqlite3` (`RegisteredModel #1` collapsed `coef=0.0` on 4 samples; `RegisteredModel #6` improved test Brier from `0.001396` uncalibrated to `0.000412` calibrated).

Limitations:
Small calibration splits (`<4` or single-class) disable calibration; `RegisteredModel #1/#2` show how tiny calibration sets can collapse `coef` to `0.0`.

Missing components:
Minimum calibration sample gate (`>= 20` and both classes) before allowing validation pass.

Dependencies:
`PlattCalibrator`, `scikit-learn`.

Recommended next action:
Require larger calibration split and reject collapsed (`coef == 0.0`) calibrators during validation.

### D18 — Brier score evaluation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
Computes `brier_score_loss` across validation, calibration, test (both calibrated and uncalibrated), and unseen-variant splits, and uses test Brier score in the promotion/validation gate.

Evidence:
- backend/apps/ml_models/baselines.py:66 (`brier_score_loss`)
- backend/apps/ml_models/predict_pipeline.py:258-303

Execution flow:
`compute_binary_classification_metrics` returns `brier_score` alongside `log_loss`, `ece`, `roc_auc`, `pr_auc`.

Runtime verification:
Passed in `ml_models/tests.py` and recorded on all `RegisteredModel` rows in `dev.sqlite3`.

Limitations:
None.

Missing components:
None.

Dependencies:
`scikit-learn.metrics.brier_score_loss`.

Recommended next action:
Keep Brier score as primary probabilistic metric.

### D19 — Comparison against a rule-based prediction baseline

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
Evaluates 4 baselines (`ConstantProbabilityBaseline`, `HistoricalFrequencyBaseline`, `RuleBasedBaseline`, `BetaBinomialStatisticalBaseline`) on the exact same test split, and `compare_champion_vs_challenger` compares against `constant_prevalence` when no champion exists.

Evidence:
- backend/apps/ml_models/baselines.py:84-164
- backend/apps/ml_models/predict_pipeline.py:265-275
- backend/apps/ml_models/registry.py:80-150

Execution flow:
Stores all 4 baseline metric dicts in `RegisteredModel.baseline_metrics`.

Runtime verification:
Passed in `ml_models/tests.py`; verified in `dev.sqlite3` (`RegisteredModel #1/#2` rule-based Brier `0.01165` beat model `0.25`; `#6` model `0.000412` beat rule-based `0.031522`).

Limitations:
Initial training validation gate (`predict_pipeline.py:296`) only checks `brier_score <= constant_prevalence.brier_score + 0.02`, NOT against `rule_based.brier_score` (`+0.02` actually lets a model slightly *worse* than constant prevalence pass!).

Missing components:
Require model to beat both `constant_prevalence` AND `rule_based` baseline on test Brier before `VALIDATED`.

Dependencies:
`baselines.py`, `NoirPredictTrainer`.

Recommended next action:
Tighten validation gate to compare strictly against `rule_based` and `historical_frequency` baselines.

### D20 — Independent training and testing datasets

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
Partitions `LabDatasetVersion` chronologically by `sequence_group_id` into disjoint `train`, `validation`, `calibration`, `test`, and optional `unseen_variant` splits.

Evidence:
- backend/apps/lab/dataset_builder.py:79-118 (`LabDatasetBuilder.build_dataset`)
- backend/apps/ml_models/predict_pipeline.py:203-208

Execution flow:
No `sequence_group_id` spans partitions (`validate_records_no_leakage`); test split is untouched during hyperparameter tuning and calibration.

Runtime verification:
Passed in `lab/tests.py` and `ml_models/tests.py`.

Limitations:
All partitions still originate from the same `LabDatasetVersion` simulation run unless separate real-world test data is provided.

Missing components:
Out-of-time / cross-project real test datasets.

Dependencies:
`LabDatasetBuilder`, `validate_records_no_leakage`.

Recommended next action:
Evaluate trained models against separate real-project `TelemetryDatasetExport` test sets.

### D21 — Handling of class imbalance

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`LogisticRegression` is instantiated with default `class_weight=None` and no oversampling, undersampling, or class-weighting logic is implemented.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:228 (`LogisticRegression(C=float(c_val), max_iter=1000, random_state=42)`)

Execution flow:
Training fits unweighted logistic regression; if failures are rare (`<5%` in real suites), unweighted Brier optimization can bias toward predicting low probabilities.

Runtime verification:
Confirmed by static inspection of `predict_pipeline.py:228`.

Limitations:
No class-imbalance strategy or configurable `class_weight` option.

Missing components:
Configurable `class_weight` (with prior-odds recalibration) or focal/stratified handling for imbalanced real suites.

Dependencies:
`scikit-learn.linear_model.LogisticRegression`.

Recommended next action:
Evaluate class-imbalance sensitivity when training on low-failure real suites.

### D22 — Handling of insufficient data

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
Training rejects `<6` training samples, single-class training labels, or empty test splits with `NoirPredictTrainingError` (HTTP `400`), and inference falls back safely when data/models are unavailable.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:209-217 (`NoirPredictTrainingError`)
- backend/apps/ml_models/calibration.py:26-32
- backend/apps/ml_models/views.py:138-140

Execution flow:
Validates minimum sample and class counts prior to fitting; calibrator skips scaling when `<4` or single-class.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
`4`-sample test splits (as seen in `RegisteredModel #1/#2` in `dev.sqlite3`) are still accepted by `not test_recs`, yielding `roc_auc: null` and `positive_count: 0`.

Missing components:
Enforce minimum test sample size and minimum positive/negative counts (e.g., `>= 10` samples and both classes in test split).

Dependencies:
`NoirPredictTrainer`.

Recommended next action:
Raise minimum test/calibration sample requirements before allowing `VALIDATED`.

### D23 — Handling of censored observations

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
Explicitly marks final or non-pass/fail sequence steps as `label_censored=True` (`next_attempt_failure_label=None`) during Lab/telemetry dataset building and excludes censored rows from supervised training/evaluation.

Evidence:
- backend/apps/lab/runner.py:364,379-388
- backend/apps/telemetry/dataset_export.py:85-100
- backend/apps/ml_models/predict_pipeline.py:180-181

Execution flow:
`_extract_partition_labeled_records` skips any record with `label_censored` True or `next_attempt_failure is None`.

Runtime verification:
Passed in `lab/tests.py`, `telemetry/tests.py`, `ml_models/tests.py`.

Limitations:
None in supervised exclusion; survival/right-censoring modeling is not used.

Missing components:
None required for next-attempt binary prediction.

Dependencies:
`LabExperimentRunner`, `TelemetryDatasetExport`, `NoirPredictTrainer`.

Recommended next action:
Preserve strict censoring exclusion.

### D24 — Prevention of training data leakage

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
Enforces strict temporal causality (`created_at__lt=prediction_timestamp`), `FORBIDDEN_LEAKY_FEATURE_KEYS` stripping (`variant`, `known_defect_category`, `test_id`, labels), train-only vectorizer fit, and group-disjoint splitting.

Evidence:
- backend/apps/telemetry/features.py:41-44,84
- backend/apps/lab/dataset_builder.py:16-56 (`FORBIDDEN_LEAKY_FEATURE_KEYS`, `validate_records_no_leakage`)
- backend/apps/ml_models/predict_pipeline.py:200-219

Execution flow:
`NoirPredictTrainer` refuses datasets where `leakage_check_passed` is `False`; `LabDatasetBuilder` fails validation on any overlap or forbidden key.

Runtime verification:
Passed in `lab/tests.py`, `telemetry/tests.py`, `ml_models/tests.py`.

Limitations:
Leakage protection applies to `LabDatasetVersion`; no automated trainer exists yet for `TelemetryDatasetExport`.

Missing components:
Ensure `TelemetryDatasetExport` feeds the same leakage-checked schema.

Dependencies:
`validate_records_no_leakage`, `TemporalFeatureExtractor`.

Recommended next action:
Keep `FORBIDDEN_LEAKY_FEATURE_KEYS` check in any future training source.

### D25 — Model validation and promotion gates

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Enforces state machine `REGISTERED -> VALIDATED -> APPROVED -> SHADOW_DEPLOYED -> ACTIVE` with SHA-256 verification and test Brier check, **but** the validation gate allows `brier_score <= constant_prevalence + 0.02` (which can pass a model worse than `constant_prevalence` and `rule_based`), and does not require minimum test positives or `roc_auc`.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:294-303
- backend/apps/ml_models/registry.py:13-77 (`ALLOWED_MODEL_TRANSITIONS`, `transition_model_state`)

Execution flow:
Blocks `VALIDATION_FAILED` models from transitioning to `APPROVED`/`ACTIVE` (`RegisteredModel #1/#2` in `dev.sqlite3`).

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3`.

Limitations:
Weak initial Brier threshold (`+ 0.02` slack over constant prevalence, ignoring `rule_based`, `roc_auc`, and sample count).

Missing components:
Stricter validation gate (require `roc_auc >= 0.7`, beat `rule_based` or `constant_prevalence` strictly, min test positives).

Dependencies:
`registry.py`, `NoirPredictTrainer`.

Recommended next action:
Tighten validation gates in `predict_pipeline.py:294-303` and `registry.py`.

### D26 — Prediction history and auditability

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Persists inference audit rows in `ShadowPredictionRecord` (and adaptive policy decisions in `AdaptiveDecisionRecord`) with feature vectors, top contributions, calibrated probabilities, model version, and observed outcomes.

Evidence:
- backend/apps/ml_models/models.py:100-148 (`ShadowPredictionRecord`), 210-250 (`AdaptiveDecisionRecord`)
- backend/apps/ml_models/predict_pipeline.py:497-513

Execution flow:
Every prediction with `record_shadow=True` writes `ShadowPredictionRecord`; campaign runs persist both `ShadowPredictionRecord` and `AdaptiveDecisionRecord`.

Runtime verification:
Passed in `ml_models/tests.py`; `dev.sqlite3` contains 16 `ShadowPredictionRecord` and 16 `AdaptiveDecisionRecord` rows.

Limitations:
`ShadowPredictionRecord` stores `observed_outcome=None` unless subsequently backfilled (no automatic post-run backfill pipeline for `ModelPredictView` calls).

Missing components:
Automatic outcome backfill on `ShadowPredictionRecord` after campaign/run completion.

Dependencies:
`ShadowPredictionRecord`, `AdaptiveDecisionRecord`.

Recommended next action:
Backfill `ShadowPredictionRecord.observed_outcome` from completed subsequent `ExecutionAttempt`s.

### D27 — Fallback when prediction quality is insufficient

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Rejects unvalidated/quarantined/aged/drifted models and falls back to `CONTINUE` (fixed budget) or `STATISTICAL_ADAPTIVE` / deterministic rules.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:418-467
- backend/apps/ml_models/adaptive_engine.py:116-148
- backend/apps/ml_models/monitoring.py:69-85

Execution flow:
Any validation failure (`VALIDATION_FAILED`), schema mismatch, integrity failure, age > 90d, or critical drift quarantine reverts execution to deterministic safety policy.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
Auto-quarantine during monitoring requires explicit `auto_quarantine=True` flag.

Missing components:
Default-on quarantine or scheduled drift checks.

Dependencies:
`NoirPredictPredictor`, `AdaptiveDecisionArbiter`.

Recommended next action:
Enable automatic drift-based fallback check inside `AdaptiveDecisionArbiter`.

### Category E — Noir-Detect: Anomaly detection

### E01 — A genuine custom anomaly detection model

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`NoirDetectTrainer` trains a genuine `sklearn.ensemble.IsolationForest` (60 trees, `contamination=0.05`) combined with per-context MAD/IQR statistical baselines (`AnomalyBaseline`) and pure-NumPy path-depth inference.

Evidence:
- backend/apps/ml_models/detect_pipeline.py:1-437 (`NoirDetectTrainer`, `AnomalyDetector`)
- backend/apps/ml_models/artifacts.py:22-85 (`serialize_isolation_forest`, `score_isolation_forest_json`)
- backend/apps/ml_models/tests.py:94-106,302-462

Execution flow:
Fits `IsolationForest` strictly on normal training telemetry with zero-variance jitter fix, calibrates 95th-percentile threshold, and exports trees to pure JSON.

Runtime verification:
Passed in `ml_models/tests.py`; `dev.sqlite3` contains 5 `Noir-Detect` versions (`id=8` `dormcare-detect v5` is `ACTIVE` champion).

Limitations:
Trained on Noir Lab normal telemetry; live `AnomalyDetector.assess` falls back to `VALIDATED`/`APPROVED` models if no `ACTIVE` champion is deployed (`detect_pipeline.py:324`).

Missing components:
Stricter `ACTIVE`-only option in production environments.

Dependencies:
`scikit-learn`, `numpy`, `AnomalyBaseline`.

Recommended next action:
Restrict `AnomalyDetector.assess` in `prod` environments to `ACTIVE` champion models only.

### E02 — Automated anomaly baseline generation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Statistical prediction

Description:
`NoirDetectTrainer.train_from_dataset()` automatically computes and persists `AnomalyBaseline` (`median`, `mad`, `q25`, `q75`, `iqr`, `mean`, `std`) grouped by `(scenario_id, workload_profile, fault_type)` from normal training runs; `TelemetryBaseline` also exists in `apps.telemetry`.

Evidence:
- backend/apps/ml_models/detect_pipeline.py:88-132
- backend/apps/ml_models/models.py:279-297 (`AnomalyBaseline`)
- backend/apps/telemetry/pipeline.py:424-480 (`TelemetryBaseline`)

Execution flow:
Groups `normal_train` records and calls `AnomalyBaseline.objects.update_or_create(...)`.

Runtime verification:
Passed in `ml_models/tests.py`; `dev.sqlite3` has 6 `AnomalyBaseline` rows.

Limitations:
Noir-Detect baselines are keyed on `lab::<scenario_id>`, whereas real `TestingCampaign` test IDs look like `test_noir_draft_1_r1` (so campaign inference falls back to `IsolationForest` + generic/missing contextual baseline unless real baselines are created).

Missing components:
Automated `AnomalyBaseline` generation from real project `ExecutionTelemetrySummary` normal runs.

Dependencies:
`NoirDetectTrainer`, `AnomalyBaseline`.

Recommended next action:
Build `AnomalyBaseline` entries per real `test_id` from verified passing `ExecutionTelemetrySummary` baselines.

### E03 — Detection of abnormal execution duration

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (Classical ML + statistical)

Description:
Detects abnormal `current_mean_latency_ms` and `recovery_duration_s` (and `ChaosReporting` detects duration/RTO spikes), **but** total `execution_duration_ms` / `avg_execution_duration_ms` is not in `ANOMALY_FEATURE_KEYS`.

Evidence:
- backend/apps/ml_models/detect_pipeline.py:22-29 (`ANOMALY_FEATURE_KEYS`)
- backend/apps/ml_models/detect_pipeline.py:285-320

Execution flow:
Evaluates `current_mean_latency_ms` and `recovery_duration_s` against `AnomalyBaseline` MAD z-score and `IsolationForest`.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
Total test-suite execution duration (`duration_ms` / `avg_execution_duration_ms`) is omitted from `ANOMALY_FEATURE_KEYS`.

Missing components:
Add `execution_duration_ms` to `ANOMALY_FEATURE_KEYS` or real-run anomaly detector.

Dependencies:
`AnomalyDetector`, `ANOMALY_FEATURE_KEYS`.

Recommended next action:
Include total `execution_duration_ms` in anomaly features when baseline exists.

### E04 — Detection of abnormal error rates

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Hybrid (Classical ML + statistical)

Description:
Monitors `current_error_rate_percent` and `current_timeout_count` via MAD z-score (with zero-variance floor) and `IsolationForest` (with zero-variance fit jitter).

Evidence:
- backend/apps/ml_models/detect_pipeline.py:23-24,156-162,285-315
- backend/apps/ml_models/tests.py:389-462 (`test_noir_detect_isolates_error_rate_when_normal_has_zero_variance`)

Execution flow:
Flags `error_rate_drift` and `timeout_surge` when observed error rate/timeouts deviate from normal baseline or trigger IsolationForest.

Runtime verification:
Passed in `ml_models/tests.py`; `dev.sqlite3` contains 3 persisted `error_rate_drift` `AnomalyEvent`s.

Limitations:
Suppresses `error_rate_drift` if `fault_expected=True`.

Missing components:
Distinguish unexpected error spikes exceeding fault-expected bounds.

Dependencies:
`AnomalyDetector`, `IsolationForest`.

Recommended next action:
Consider upper-bound severity check even when a fault is active.

### E05 — Detection of abnormal dependency behavior

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Hybrid (Classical ML + statistical)

Description:
Detects dependency latency/error effects indirectly via HTTP `current_mean_latency_ms`, `current_error_rate_percent`, `current_timeout_count`, and `current_throughput_rps` (including Noir Lab DB/cache endpoints), **but** `db_metrics` and `dependency_metrics` from `ExecutionTelemetrySummary` are not included in `ANOMALY_FEATURE_KEYS`.

Evidence:
- backend/apps/ml_models/detect_pipeline.py:22-29
- backend/apps/telemetry/models.py:114-120 (`db_metrics`, `dependency_metrics`)

Execution flow:
Scores HTTP-level dependency symptoms; does not directly inspect DB connection pool or dependency-specific counters.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
No dependency-specific feature vectorization (`db_metrics` / `dependency_metrics`) in `AnomalyDetector`.

Missing components:
Extract `db_metrics` and `dependency_metrics` fields into `AnomalyDetector`.

Dependencies:
`ExecutionTelemetrySummary`, `AnomalyDetector`.

Recommended next action:
Feed DB pool/query latency metrics into `AnomalyDetector`.

### E06 — Detection of abnormal resource utilization

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (Classical ML + statistical)

Description:
Detects abnormal `target_memory_mb` (IsolationForest + MAD) and `memory_growth_mb > 5.0` (`memory_leak`), **but** CPU utilization (`target_cpu_percent` / `cpu_utilization_variation`) is not in `ANOMALY_FEATURE_KEYS`.

Evidence:
- backend/apps/ml_models/detect_pipeline.py:25,316-320,362-366
- cli/internal/telemetry/collector.go:88-96 (`target_cpu_percent` marked `UNAVAILABLE`)

Execution flow:
Tracks `target_memory_mb` in the 6-feature vector and `memory_growth_mb > 5.0` rule.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
CPU utilization is not monitored by `AnomalyDetector` (and Go CLI `target_cpu_percent` is `UNAVAILABLE`).

Missing components:
Real target container CPU/memory stats collection (`docker stats`) and CPU features in `AnomalyDetector`.

Dependencies:
`AnomalyDetector`, `cli/internal/telemetry`.

Recommended next action:
Collect target container CPU/memory via `docker stats` in Go CLI.

### E07 — Detection of abnormal latency

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Hybrid (Classical ML + statistical)

Description:
Monitors `current_mean_latency_ms` and `recovery_duration_s` via MAD z-score (`>= 3.5`) and `IsolationForest`, classifying `latency_spike` and `slow_recovery`.

Evidence:
- backend/apps/ml_models/detect_pipeline.py:22,26,356-370
- backend/apps/ml_models/tests.py:302-366

Execution flow:
Detects mean latency and recovery spikes outside baseline MAD bounds or multivariate IsolationForest boundary.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
Monitors `current_mean_latency_ms` (mean), not tail latency (`p95`/`p99`) in `ANOMALY_FEATURE_KEYS`.

Missing components:
Include `p95_latency_ms` / `p99_latency_ms` in `ANOMALY_FEATURE_KEYS` when sample-gated.

Dependencies:
`AnomalyDetector`, `AnomalyBaseline`.

Recommended next action:
Add tail latency features (`p95`) to `Noir-Detect` feature schema.

### E08 — Multivariate anomaly detection

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`NoirDetectTrainer` fits `IsolationForest` jointly over the 6-dimensional vector `[current_mean_latency_ms, current_error_rate_percent, current_timeout_count, target_memory_mb, recovery_duration_s, current_throughput_rps]`.

Evidence:
- backend/apps/ml_models/detect_pipeline.py:22-29,150-177
- backend/apps/ml_models/artifacts.py:22-85

Execution flow:
Trained trees partition the 6-feature space simultaneously; `score_isolation_forest_json` computes mean normalized path length across all 60 trees.

Runtime verification:
Passed in `ml_models/tests.py` (`test_isolation_forest_json_serialization_matches_sklearn`).

Limitations:
Trained only on Noir Lab normal vectors (6 features).

Missing components:
Expand multivariate vector to include CPU, p95 latency, and DB metrics.

Dependencies:
`scikit-learn.ensemble.IsolationForest`, `numpy`.

Recommended next action:
Validate multivariate detector on real multi-metric production telemetry.

### E09 — Anomaly scoring

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Hybrid (Classical ML + statistical)

Description:
Computes continuous `isolation_forest_score` in `(0, 1]`, statistical `mad_z_score`, and normalized `severity_score` in `[0.0, 1.0]` mapped to `low`/`medium`/`high`/`critical`.

Evidence:
- backend/apps/ml_models/detect_pipeline.py:336-380
- backend/apps/ml_models/artifacts.py:42-85

Execution flow:
Combines max statistical MAD severity and normalized IsolationForest threshold exceedance into `severity_score`.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3` (`AnomalyEvent` #1-#3).

Limitations:
None in scoring computation.

Missing components:
None.

Dependencies:
`AnomalyDetector`, `score_isolation_forest_json`.

Recommended next action:
Expose score breakdown clearly in `AnomalyWorkspace.tsx`.

### E10 — Configurable anomaly thresholds

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (Classical ML + statistical)

Description:
`NoirDetectTrainer` accepts `contamination` (default `0.05`) and derives `threshold_score` at the 95th calibration percentile, **but** `z_mad >= 3.5`, `memory_growth_mb > 5.0`, `severity_score >= 0.50`, and veto `0.75` are hardcoded constants.

Evidence:
- backend/apps/ml_models/detect_pipeline.py:139,174,307,317,374
- backend/apps/ml_models/adaptive_engine.py:130 (`>= 0.75`)

Execution flow:
`ModelTrainView` forwards `contamination` if passed (no CLI flag exposes it); runtime assessment uses hardcoded `3.5`/`0.50` thresholds.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
Operators cannot tune anomaly sensitivity thresholds per project or environment without code changes.

Missing components:
Project-level `AnomalyPolicy` / threshold settings and CLI `--contamination` flag.

Dependencies:
`NoirDetectTrainer`, `AnomalyDetector`.

Recommended next action:
Store configurable `z_mad_threshold`, `severity_threshold`, and `contamination` on project policy.

### E11 — Model training

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`NoirDetectTrainer.train_from_dataset()` trains `IsolationForest` strictly on `anomaly_label == 'normal'` training rows, fits `AnomalyBaseline`s, calibrates `threshold_score`, and registers `RegisteredModel` (`Noir-Detect`).

Evidence:
- backend/apps/ml_models/detect_pipeline.py:57-249
- backend/apps/ml_models/views.py:116-143
- POST `/api/project/<id>/ml/models/train/` with `capability='Noir-Detect'`

Execution flow:
Validates project & leakage check, extracts normal training rows (`>= 4` required), trains `IsolationForest`, computes metrics, and saves JSON artifact.

Runtime verification:
Passed in `ml_models/tests.py`; `dev.sqlite3` contains 5 trained `Noir-Detect` models.

Limitations:
Minimum normal training sample threshold is only `4` (`detect_pipeline.py:85`); `RegisteredModel #7` trained on just 6 normal samples.

Missing components:
Higher minimum sample requirement (e.g., `>= 30` normal samples) for production promotion.

Dependencies:
`LabDatasetVersion`, `NoirDetectTrainer`.

Recommended next action:
Raise minimum normal sample requirement for `APPROVED`/`ACTIVE` promotion.

### E12 — Model evaluation

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Evaluates `threshold_score`, `false_positive_rate`, and `detection_recall` on calibration/validation normal and abnormal splits, **but** omits `precision`, `f1`, and `false_negative_rate` and stores identical dicts in `calibration_metrics` and `test_metrics` without evaluating the untouched `test` partition separately.

Evidence:
- backend/apps/ml_models/detect_pipeline.py:187-240
- backend/apps/ml_models/tests.py:310-335

Execution flow:
Line 236–237 writes the exact same `cal_metrics` dictionary into both `calibration_metrics` and `test_metrics` (`test_metrics=cal_metrics`), so there is no independent untouched test-split evaluation!

Runtime verification:
Passed in `ml_models/tests.py` and observed in `dev.sqlite3` (`RegisteredModel #3,#4,#5,#7,#8`).

Limitations:
No independent `test` split evaluation for `Noir-Detect` (`test_metrics` duplicates `calibration_metrics`), and no `precision`/`FNR` metrics.

Missing components:
Evaluate `Noir-Detect` on the separate `test` split (`test_recs`) and compute `precision`, `FPR`, `FNR`, `recall`, `F1`.

Dependencies:
`NoirDetectTrainer`.

Recommended next action:
Fix `detect_pipeline.py:187-237` to evaluate `Noir-Detect` separately on `test` and `unseen_variant` splits.

### E13 — Recall measurement

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Computes and persists `detection_recall` (`np.mean(ab_scores > threshold_score)`) on abnormal calibration samples and gates `validation_passed` on `detection_recall >= 0.5`.

Evidence:
- backend/apps/ml_models/detect_pipeline.py:189-200

Execution flow:
Scores all `abnormal` calibration samples against `threshold_score` and stores `detection_recall` in `calibration_metrics`/`test_metrics`.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3` (`id=5` `recall=0.0` quarantined; `id=8` `recall=0.8`).

Limitations:
Measured on `calibration` split rather than untouched `test` split.

Missing components:
Compute `detection_recall` on held-out `test` split.

Dependencies:
`NoirDetectTrainer`.

Recommended next action:
Evaluate recall on untouched `test` split as well.

### E14 — Precision measurement

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No anomaly detection `precision` metric is computed or stored anywhere in `NoirDetectTrainer` or `AnomalyDetector`.

Evidence:
- backend/apps/ml_models/detect_pipeline.py:187-238 (only `threshold_score`, `false_positive_rate`, `detection_recall` stored)

Execution flow:
Inspected `detect_pipeline.py`; `precision` is absent from `cal_metrics` and `test_metrics`.

Runtime verification:
Confirmed by static inspection and `dev.sqlite3` `RegisteredModel` rows.

Limitations:
Without precision, high false-alarm rates under low anomaly prevalence go unmeasured.

Missing components:
Compute `precision` and `f1` across combined normal+abnormal held-out `test` split.

Dependencies:
`NoirDetectTrainer`.

Recommended next action:
Add `precision` and `f1` calculation in `detect_pipeline.py`.

### E15 — False positive rate measurement

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Computes `false_positive_rate` (`np.mean(cal_scores > threshold_score)` on normal samples) during `NoirDetectTrainer.train_from_dataset()`.

Evidence:
- backend/apps/ml_models/detect_pipeline.py:187-205

Execution flow:
Evaluates normal calibration (or fallback normal train) samples exceeding `threshold_score`.

Runtime verification:
Passed in `ml_models/tests.py`; verified in `dev.sqlite3` (`v1`: `0.25`, `v5`: `0.125`).

Limitations:
Falls back to `normal_train` if `normal_cal` is empty, which would measure in-sample FPR.

Missing components:
Separate untouched normal test-split FPR.

Dependencies:
`NoirDetectTrainer`.

Recommended next action:
Evaluate FPR on untouched `test` split and forbid in-sample fallback for `VALIDATED`.

### E16 — False negative measurement

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No explicit `false_negative_rate` or `false_negatives` count is computed or persisted by `NoirDetectTrainer` (only `detection_recall` is stored).

Evidence:
- backend/apps/ml_models/detect_pipeline.py:187-238

Execution flow:
Inspected `cal_metrics` dict in `detect_pipeline.py` and `dev.sqlite3`; no FNR field exists.

Runtime verification:
Confirmed by static inspection.

Limitations:
Operators must manually infer `1 - detection_recall`.

Missing components:
Compute and store `false_negative_rate` and confusion counts (`tp`, `fp`, `tn`, `fn`).

Dependencies:
`NoirDetectTrainer`.

Recommended next action:
Store full confusion counts (`tp`, `fp`, `tn`, `fn`, `false_negative_rate`).

### E17 — Anomaly event generation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Hybrid (Classical ML + statistical)

Description:
`AnomalyDetector.assess(..., persist_event=True)` generates or increments `AnomalyEvent` rows (deduplicating active `DETECTED`/`ONGOING` events per `(project, test_id, environment, anomaly_type)`).

Evidence:
- backend/apps/ml_models/detect_pipeline.py:390-425
- backend/apps/ml_models/models.py:300-354 (`AnomalyEvent`)
- backend/apps/campaigns/coordinator.py:871-881

Execution flow:
Creates `AnomalyEvent` with `severity_score`, `severity_label`, `observed_metrics`, `baseline_context`, and `explanation`, or increments `occurrence_count` on repeat detection.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3` (3 `AnomalyEvent` rows).

Limitations:
Only generated during `TestingCampaign` execution or explicit `POST /ml/anomalies/` calls.

Missing components:
Emit anomaly events during `FaultInjection` and `noir regression` runs too.

Dependencies:
`AnomalyDetector`, `AnomalyEvent`, `CampaignOrchestrator`.

Recommended next action:
Call `AnomalyDetector.assess` in `RegressionPilotView.record` / `FaultInjection`.

### E18 — Persistent anomaly history

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Persists all `AnomalyEvent` records with timestamps (`first_seen_at`, `last_seen_at`, `resolved_at`), `occurrence_count`, `status`, and foreign keys to `project`, `campaign`, `test_run`, and `registered_model`.

Evidence:
- backend/apps/ml_models/models.py:300-354
- backend/apps/ml_models/views.py:407-440 (`AnomalyListAssessView.get`)

Execution flow:
Queryable per project via `GET /api/project/<id>/ml/anomalies/`.

Runtime verification:
Passed in `ml_models/tests.py`; `dev.sqlite3` contains 3 `AnomalyEvent` rows.

Limitations:
`GET` caps response to `[:100]` without pagination.

Missing components:
Pagination/filtering by severity, status, and environment.

Dependencies:
`AnomalyEvent`.

Recommended next action:
Add pagination and query filters to `AnomalyListAssessView.get`.

### E19 — CLI anomaly inspection

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`noir anomaly list` fetches and prints persistent `AnomalyEvent`s and `AnomalyBaseline`s from `GET /api/project/<id>/ml/anomalies/`.

Evidence:
- cli/cmd/ml_commands.go:284-307 (`noir anomaly list`)
- cli/cmd/intelligence_phases_test.go:40 (`TestPhase10To14CommandsRegistered`)

Execution flow:
Requires connected project and auth tokens; prints indented JSON.

Runtime verification:
Command registration tested in `make -C cli test`; live endpoint tested in `ml_models/tests.py`.

Limitations:
Always dumps raw JSON regardless of `--json` flag; no filtering flags (`--status`, `--severity`).

Missing components:
Human-readable table summary when `--json` is false, plus `--status`/`--severity` flags.

Dependencies:
`cli/cmd/ml_commands.go`, `AnomalyListAssessView`.

Recommended next action:
Add summary table formatting and `--status` filter to `noir anomaly list`.

### E20 — Frontend anomaly visualization

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Conventional software automation

Description:
`AnomalyWorkspace.tsx` displays `baselineCount`, `events.length`, severity badges, `anomaly_type`, `status`, and `occurrence_count`, **but** has no time-series chart, no baseline comparison visualization, no error alert on fetch failure, and its action buttons omit `Content-Type: application/json`.

Evidence:
- frontend/src/components/AnomalyWorkspace.tsx:1-132
- frontend/src/pages/ProjectAnalyticsPage.tsx:150

Execution flow:
Renders list cards inside `ProjectAnalyticsPage`.

Runtime verification:
TypeScript lint passed; static code review revealed missing `Content-Type` header on `POST` actions (`L43-46`).

Limitations:
No visualization charts, no error banner, no `explanation`/`observed_metrics` drill-down, and `POST` actions send `text/plain` causing HTTP `415` on DRF.

Missing components:
Fix `'Content-Type': 'application/json'` header in `handleAction`, add error banner, and render `stat_findings`/baseline chart.

Dependencies:
`AnomalyWorkspace.tsx`, `AnomalyListAssessView`.

Recommended next action:
Add `'Content-Type': 'application/json'` and `checkAndRefreshToken()` in `AnomalyWorkspace.tsx`.

### E21 — Anomaly acknowledgement and resolution actions

Implementation status: BROKEN
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Conventional software automation

Description:
Backend (`AnomalyEventActionView`) and CLI (`noir anomaly action <id> --action acknowledge|resolve|dismiss`) work properly, **but** the frontend `AnomalyWorkspace.tsx` `handleAction` omits `'Content-Type': 'application/json'` in `apiFetch`, causing DRF `JSONParser` to reject browser action clicks with HTTP `415 Unsupported Media Type`.

Evidence:
- backend/apps/ml_models/views.py:441-456 (`AnomalyEventActionView`)
- cli/cmd/ml_commands.go:309-332 (`noir anomaly action`)
- frontend/src/components/AnomalyWorkspace.tsx:42-50 (`handleAction` missing `Content-Type`)

Execution flow:
CLI sends `application/json` (`client.go:167`) and succeeds; frontend `fetch()` with `JSON.stringify({ action })` and no `Content-Type` header defaults to `text/plain;charset=UTF-8`, failing on DRF.

Runtime verification:
Backend/CLI contract verified in `ml_models/tests.py:354` (`POST .../action/ 200`); frontend brokenness confirmed via static inspection of `api.ts:106-117` and `AnomalyWorkspace.tsx:43-46`.

Limitations:
Frontend anomaly buttons fail silently (no error UI even on 415).

Missing components:
Add `headers: { 'Content-Type': 'application/json' }` and UI error handling in `AnomalyWorkspace.tsx`.

Dependencies:
`AnomalyEventActionView`, `AnomalyWorkspace.tsx`, `apiFetch`.

Recommended next action:
Fix `Content-Type` header in `AnomalyWorkspace.tsx:43-46` (or default in `apiFetch`).

### E22 — Champion model deployment

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Supports promoting `Noir-Detect` models through `APPROVED -> SHADOW_DEPLOYED -> ACTIVE` (`is_champion=True`, atomic deprecation of prior champion), and `dev.sqlite3` has `dormcare-detect v5` (`id=8`) deployed as `ACTIVE` champion.

Evidence:
- backend/apps/ml_models/registry.py:37-77 (`transition_model_state`)
- backend/apps/ml_models/views.py:163-175 (`ModelTransitionView`)
- cli/cmd/ml_commands.go:102-132 (`noir model deploy`)

Execution flow:
Atomically promotes validated & integrity-verified `Noir-Detect` model to `ACTIVE` champion.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3` (`RegisteredModel #8`, `is_champion=1`, `ACTIVE`).

Limitations:
`noir model list` bug (`ml_commands.go:46,79`) hides `Noir-Detect` models by default unless `--capability ""` or `--capability Noir-Detect` is passed.

Missing components:
Fix shared `capability` variable in `cli/cmd/ml_commands.go`.

Dependencies:
`RegisteredModel`, `ModelPromotionEvent`.

Recommended next action:
Fix `--capability` variable scoping in `cli/cmd/ml_commands.go`.

### E23 — Live inference integration

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (Classical ML + statistical)

Description:
Live `AnomalyDetector.assess()` runs automatically on every completed `TestingCampaign` attempt (`coordinator.py:871-881`) and vetoes `ML_ADAPTIVE` early stopping if `severity_score >= 0.75`, **but** is not integrated into `noir regression`, `FaultInjection`, or `noir test`.

Evidence:
- backend/apps/campaigns/coordinator.py:871-881,909
- backend/apps/ml_models/adaptive_engine.py:130
- backend/apps/ml_models/detect_pipeline.py:322-375

Execution flow:
`coordinator.py` builds `feat_dict` from `TemporalFeatureExtractor` + attempt `measurements` and invokes `AnomalyDetector().assess(..., persist_event=True)`.

Runtime verification:
Passed in `campaigns/tests.py` and `ml_models/tests.py`.

Limitations:
`coordinator.py` does not pass `current_timeout_count`, `recovery_duration_s`, or `current_throughput_rps` into `feat_dict`, and `AnomalyDetector` accepts `VALIDATED`/`APPROVED` models even if not `ACTIVE`.

Missing components:
Pass complete 6-metric telemetry from `ExecutionTelemetrySummary` into `AnomalyDetector` and enforce `ACTIVE` in prod.

Dependencies:
`CampaignOrchestrator`, `AnomalyDetector`.

Recommended next action:
Hydrate `feat_dict` in `coordinator.py` from `ExecutionTelemetrySummary`.

### E24 — Anomaly explanations

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (Classical ML + statistical)

Description:
Generates JSON `explanation` containing `stat_findings` (metric, observed value, `baseline_median`, `mad_z_score` or `rule`), `isolation_forest_score`, `isolation_forest_threshold`, `expected_during_fault`, and semantic note.

Evidence:
- backend/apps/ml_models/detect_pipeline.py:382-388
- backend/apps/ml_models/models.py:326 (`AnomalyEvent.explanation`)

Execution flow:
Returned in `assess()` response and persisted on `AnomalyEvent.explanation`.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3` (`AnomalyEvent #1-#3`).

Limitations:
Not surfaced with detailed metric breakdowns in `AnomalyWorkspace.tsx`.

Missing components:
Expandable `explanation` breakdown in `AnomalyWorkspace.tsx`.

Dependencies:
`AnomalyDetector`, `AnomalyEvent`.

Recommended next action:
Render `stat_findings` and IsolationForest scores in `AnomalyWorkspace.tsx`.

### E25 — Integration with autonomous investigation

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Hybrid (ML + deterministic)

Description:
Anomalies veto `ML_ADAPTIVE` early stopping (`severity >= 0.75`) inside `TestingCampaign` so testing continues, **but** detecting an anomaly does NOT trigger autonomous root-cause investigation, diagnostic experiments, or regression draft generation.

Evidence:
- backend/apps/ml_models/adaptive_engine.py:130,150-152
- backend/apps/campaigns/coordinator.py:871-922

Execution flow:
`coordinator.py` passes `anomaly_severity` to `AdaptiveDecisionArbiter`; high severity prevents `STOP_SUFFICIENT_EVIDENCE`.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
No autonomous follow-up diagnostic test selection or root-cause workflow is triggered on anomaly detection.

Missing components:
Hook anomaly events to trigger `RUN_DIAGNOSTIC_TEST` or diagnostic campaign items.

Dependencies:
`AnomalyDetector`, `AdaptiveDecisionArbiter`, `CampaignOrchestrator`.

Recommended next action:
Implement anomaly-triggered diagnostic follow-up actions in `CampaignOrchestrator`.

### Category F — Noir-Diagnose: Intelligent failure diagnosis

### F01 — Dedicated Noir-Diagnose model or equivalent functionality

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`Capability.NOIR_DIAGNOSE` is only a placeholder string constant in `intelligence/contracts.py` mapped to `DeterministicUnavailableProvider`; `RegisteredModel.CapabilityChoice` only allows `Noir-Predict` and `Noir-Detect`.

Evidence:
- backend/apps/intelligence/contracts.py:17 (`NOIR_DIAGNOSE = 'Noir-Diagnose'`) 
- backend/apps/intelligence/interfaces.py:1-140 (`DeterministicUnavailableProvider`)
- backend/apps/ml_models/models.py:23-25 (`CapabilityChoice`)

Execution flow:
Querying `default_registry.get_provider(Capability.NOIR_DIAGNOSE, ...)` returns `available=False`, `validation_status='unavailable'`. Rule-based `RootCauseIndicator` exists separately in `chaos_reporting.py:717-779`.

Runtime verification:
Confirmed by static inspection across `ml_models/` and `intelligence/`.

Limitations:
No `Noir-Diagnose` model, trainer, or predictor exists.

Missing components:
Dedicated `Noir-Diagnose` multi-class ML classifier and diagnostic engine.

Dependencies:
`apps.ml_models`, `apps.intelligence`.

Recommended next action:
Design and train `Noir-Diagnose` on `LabDatasetVersion` `failure_class` labels.

### F02 — Failure classification training data

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Supporting ML infrastructure

Description:
`LabDatasetBuilder` emits ground-truth `labels['failure_class']` (`none`, `database`, `cache`, `network`, `resource`, `worker`, `recovery`, `fallback`, `timeout`) in `LabDatasetVersion`, **but** no `Noir-Diagnose` training pipeline consumes it.

Evidence:
- backend/apps/lab/models.py:39 (`LabExperimentRun.failure_class`)
- backend/apps/lab/dataset_builder.py:140-165 (`labels['failure_class']`)
- noir-lab/scenarios/library.py:1-107

Execution flow:
`LabExperimentRunner` sets `failure_class` from scenario failure class or variant defect category; `LabDatasetBuilder` exports it in `records`.

Runtime verification:
Passed in `lab/tests.py` and verified in `dev.sqlite3` `LabDatasetVersion` records.

Limitations:
Unused by any ML trainer; not populated for real-world `RegressionExecution` failures.

Missing components:
`Noir-Diagnose` dataset loader and real-world human-labeled failure classes.

Dependencies:
`LabDatasetVersion`, `LabExperimentRun`.

Recommended next action:
Wire `labels['failure_class']` into a `Noir-Diagnose` training pipeline.

### F03 — ML-based failure classification

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No machine learning failure classifier exists anywhere in the codebase.

Evidence:
- backend/apps/ml_models/ (contains only `predict_pipeline.py` and `detect_pipeline.py`)
- backend/apps/projects/chaos_reporting.py:717-779 (rule-based only)

Execution flow:
Inspected all files in `apps/ml_models/` and `apps/intelligence/`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Failure categorization uses hardcoded `if/elif` rules.

Missing components:
`NoirDiagnoseTrainer` and `NoirDiagnosePredictor`.

Dependencies:
`scikit-learn`, `LabDatasetVersion`.

Recommended next action:
Implement supervised failure classifier in `apps/ml_models/diagnose_pipeline.py`.

### F04 — Prediction of likely failure categories

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No probabilistic or ML prediction over failure categories is implemented; only deterministic `RootCauseIndicator` and `AnomalyDetector.anomaly_type` rules exist.

Evidence:
- backend/apps/ml_models/models.py:23-25
- backend/apps/projects/chaos_reporting.py:717-779

Execution flow:
Inspected `ml_models/` and `chaos_reporting.py`.

Runtime verification:
Confirmed by static inspection.

Limitations:
No multi-class category probabilities.

Missing components:
Multi-class probability output across failure categories.

Dependencies:
`Noir-Diagnose`.

Recommended next action:
Output calibrated top-k category probabilities in future `Noir-Diagnose`.

### F05 — Database failure diagnosis

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Deterministic rule-based intelligence

Description:
Noir Lab simulates `db_connection_interruption` (`failure_class='database'`), and `chaos_reporting.py` flags generic `F-CONN-DROP`/`F-HTTP-5XX`, **but** there is no database-specific diagnostic ruleset or ML classifier.

Evidence:
- noir-lab/scenarios/library.py:8-22 (`db_connection_interruption`)
- backend/apps/projects/chaos_reporting.py:717-779 (`RootCauseIndicator` has no DB-specific indicator)
- backend/apps/telemetry/models.py:114 (`ExecutionTelemetrySummary.db_metrics`)

Execution flow:
`ExecutionTelemetrySummary.db_metrics` exists as a JSON field, but neither `RootCauseIndicator` nor `AnomalyDetector` diagnoses DB failures specifically.

Runtime verification:
Lab scenario tested in `lab/tests.py`.

Limitations:
No DB-specific diagnostic logic.

Missing components:
DB diagnostic rules/features over `db_metrics` (pool exhaustion, lock timeouts, connection errors).

Dependencies:
`db_metrics`, `Noir-Diagnose`.

Recommended next action:
Add DB metric extractors and DB-specific diagnostic indicators.

### F06 — Network failure diagnosis

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Deterministic rule-based intelligence

Description:
`FindingDetector` and `RootCauseIndicator` correlate latency spikes/connection drops/5xx errors under `network_delay`/`network_loss` chaos runs, and `AnomalyDetector` flags `latency_spike`/`error_rate_drift`, without ML diagnosis.

Evidence:
- backend/apps/projects/chaos_reporting.py:395-490,717-779
- backend/apps/ml_models/detect_pipeline.py:356-365

Execution flow:
Rule checks evaluate `F-LAT-SPIKE`, `F-CONN-DROP`, `F-HTTP-5XX` against `fault_type`.

Runtime verification:
Passed in `test_report_engine.py`.

Limitations:
Cannot diagnose real network partition vs DNS vs TLS vs congestion beyond configured fault type.

Missing components:
Multi-signal network diagnostics.

Dependencies:
`chaos_reporting.py`, `AnomalyDetector`.

Recommended next action:
Incorporate network-level telemetry signals when diagnosing failures.

### F07 — Resource exhaustion diagnosis

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Deterministic rule-based intelligence

Description:
`RootCauseIndicator` maps `F-LAT-SPIKE + cpu_stress` to thread starvation, `FindingDetector` detects `F-CPU-INEFFECTIVE`/`F-MEMORY-LOW-PRESSURE`, and `AnomalyDetector` detects `memory_leak` (`memory_growth_mb > 5.0`), without ML diagnosis.

Evidence:
- backend/apps/projects/chaos_reporting.py:490-545,745-755
- backend/apps/ml_models/detect_pipeline.py:316-320,362-366

Execution flow:
Uses static parameter/metric rules to flag CPU thread starvation or memory growth.

Runtime verification:
Passed in `test_report_engine.py` and `ml_models/tests.py`.

Limitations:
Does not measure target host CPU/OOM-killer cgroup events during real regression runs.

Missing components:
Target container OOM/cgroup throttling telemetry + diagnostic rules.

Dependencies:
`chaos_reporting.py`, `AnomalyDetector`.

Recommended next action:
Collect container `oom_killed` and cgroup CPU throttling metrics from Docker inspect.

### F08 — Application logic failure diagnosis

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No capability diagnoses application logic bugs (only `intelligence/reporting.py:76` notes an assertion failed and cannot isolate app code vs env state).

Evidence:
- backend/apps/intelligence/reporting.py:76
- backend/apps/projects/chaos_reporting.py:717-779

Execution flow:
Static inspection confirms no stack-trace, AST, or logic failure diagnosis.

Runtime verification:
Confirmed by static inspection.

Limitations:
Cannot isolate application bugs from code diffs or tracebacks.

Missing components:
Traceback/assertion-diff analyzer and commit-regression attribution.

Dependencies:
`TestCaseResult.message`, Git diff.

Recommended next action:
Build assertion/traceback clustering and commit blame correlation.

### F09 — Dependency failure diagnosis

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Deterministic rule-based intelligence

Description:
`RootCauseIndicator` flags `F-HTTP-5XX` as unhandled upstream/dependency timeout, and `breakpoint_campaign.py` isolates `network_delay` vs `workers` on the Lab DB dependency, without ML or multi-service dependency tracing.

Evidence:
- backend/apps/projects/chaos_reporting.py:755-765
- noir-lab/breakpoint_campaign.py:101-110

Execution flow:
Maps `F-HTTP-5XX` finding to upstream dependency error handling recommendation.

Runtime verification:
Passed in `test_report_engine.py`.

Limitations:
Cannot pinpoint which downstream dependency failed in a multi-service architecture.

Missing components:
Distributed trace / span attribution (`trace_id`/`span_id`) into diagnosis.

Dependencies:
`StructuredLogEvent`, `otel.py`.

Recommended next action:
Correlate failed spans from `otel.py` `resourceSpans` with failure reports.

### F10 — Configuration-related failure diagnosis

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Deterministic rule-based intelligence

Description:
`FindingDetector` flags `CONFIGURED_IMPAIRMENT_VS_OBSERVED_IMPACT`, `F-PROBE-NONE`, and missing readiness/drain (`F-CONN-DROP`), without diagnosing app config files.

Evidence:
- backend/apps/projects/chaos_reporting.py:350-450,735-745

Execution flow:
Detects mismatches between configured fault parameters/probes and observed target impact.

Runtime verification:
Passed in `test_report_engine.py`.

Limitations:
Does not inspect application configuration files (env vars, timeouts, pool sizes).

Missing components:
Config-diff correlation and timeout/pool misconfiguration checks.

Dependencies:
`chaos_reporting.py`.

Recommended next action:
Correlate config file changes in Git diffs with failure regressions.

### F11 — Multi-fault diagnosis

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Numerical search and optimization

Description:
Only `noir-lab/breakpoint_campaign.py` isolates two overlapping settings (`network_delay` + simulated `workers`) via a delay-only control (`requires_combination_in_trials`); no general multi-fault diagnosis exists for real apps or >2 faults.

Evidence:
- noir-lab/breakpoint_campaign.py:101-110
- backend/apps/projects/chaos_reporting.py:717-779 (single `fault_type` only)

Execution flow:
Control probe checks whether network delay alone reproduces the combined breach.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py`.

Limitations:
Limited to 2 simulated settings in Noir Lab shop fixture.

Missing components:
General multi-fault attribution across real microservices.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Extend attribution controls to real multi-fault campaign runs.

### F12 — Ranking of possible causes

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`RootCauseIndicator` emits an unranked list of matching `if`-conditions (`LOW`/`MEDIUM`/`HIGH` confidence labels) without probabilistic or likelihood ranking.

Evidence:
- backend/apps/projects/chaos_reporting.py:717-779

Execution flow:
Appends rules in fixed code order; no scoring or sorting by posterior probability.

Runtime verification:
Confirmed by static inspection.

Limitations:
Causes are not ranked by empirical evidence strength.

Missing components:
Probabilistic/ML cause ranking (`Noir-Diagnose`).

Dependencies:
`chaos_reporting.py`.

Recommended next action:
Sort inferred causes by evidence score or ML class probability.

### F13 — Confidence and uncertainty reporting

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`RootCauseIndicator` attaches `confidence` (`HIGH`/`MEDIUM`/`LOW`), `HypothesisEvaluator` attaches `confidence` + `evidence_quality`, and `DecisionExplanation` reports explicit `uncertainties`.

Evidence:
- backend/apps/projects/chaos_reporting.py:215-327,717-779
- backend/apps/intelligence/reporting.py:42-135

Execution flow:
Confidence strings are computed from sample gating and finding triggers; uncertainties enumerate missing data.

Runtime verification:
Passed in `test_report_engine.py` and `intelligence/tests.py`.

Limitations:
Heuristic categorical labels (`HIGH`/`MEDIUM`/`LOW`) rather than calibrated diagnostic probabilities.

Missing components:
Calibrated diagnostic confidence scores.

Dependencies:
`chaos_reporting.py`, `intelligence/reporting.py`.

Recommended next action:
Provide calibrated probabilities once `Noir-Diagnose` exists.

### F14 — Evidence supporting each diagnosis

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`RootCauseIndicator` attaches `supporting_findings` (`F-*` IDs) and `DecisionExplanation` attaches `observed_facts` and `supporting_run_ids`.

Evidence:
- backend/apps/projects/chaos_reporting.py:725-779
- backend/apps/intelligence/reporting.py:67-115

Execution flow:
Links every inferred cause to the finding IDs or run IDs that triggered it.

Runtime verification:
Passed in `test_report_engine.py` and `intelligence/tests.py`.

Limitations:
Heuristic evidence links only.

Missing components:
Metric/log-line citations per diagnosed cause.

Dependencies:
`RootCauseIndicator`, `DecisionExplanation`.

Recommended next action:
Include exact metric values and log excerpts in each diagnostic entry.

### F15 — Recommended verification experiments

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`DecisionExplanation.next_checks`, `RecommendationEngine`, and `ExperimentRecommendationsView` suggest follow-up checks/experiments, **but** they are not driven by an ML diagnosis model and `ExperimentRecommendationsView` is decoupled from `RootCauseIndicator`.

Evidence:
- backend/apps/projects/experiment_recommendations.py:113-154
- backend/apps/intelligence/templates.py:298-368
- backend/apps/intelligence/reporting.py:70-115

Execution flow:
`recommend_chaos_experiments` prioritizes untested/failed fault types; `RecommendationEngine` suggests remediation + re-test checks.

Runtime verification:
Passed in `test_ai_recommendations.py` and `test_report_engine.py`.

Limitations:
Suggestions are static template mappings, not dynamically parameterized to isolate competing diagnostic hypotheses.

Missing components:
Hypothesis-discriminating verification experiment synthesis.

Dependencies:
`ExperimentRecommendationsView`, `RecommendationEngine`.

Recommended next action:
Link `RootCauseIndicator` directly to pre-filled `FaultInjection` verification configs.

### F16 — Distinction between correlation and causation

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Explicitly disclaims causation in deterministic outputs (`build_failure_group_summary` states it does not diagnose root cause; `DecisionExplanation` isolates `observed_facts` vs `suspected_causes`; `breakpoint_campaign.py` runs delay-only/CPU-only control probes), **but** lacks causal inference/interventional modeling for general failures.

Evidence:
- backend/apps/intelligence/reporting.py:42-135,208
- backend/apps/ml_models/detect_pipeline.py:387
- noir-lab/breakpoint_campaign.py:66-70,101-110

Execution flow:
Control experiments in `breakpoint_campaign.py` test counterfactual isolation; reporting modules explicitly warn against inferring causation from correlation alone.

Runtime verification:
Passed in `intelligence/tests.py`, `lab/tests.py`.

Limitations:
Only `breakpoint_campaign.py` performs automated counterfactual control experiments.

Missing components:
Automated counterfactual control runs in general chaos/regression workflows.

Dependencies:
`intelligence/reporting.py`, `breakpoint_campaign.py`.

Recommended next action:
Run baseline/single-factor control probes automatically during multi-factor campaigns.

### F17 — Human feedback on diagnostic correctness

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No API, DB field, or UI widget allows users to confirm, reject, or label diagnostic root-cause accuracy (only `AnomalyEvent` has `acknowledge`/`resolve`/`dismiss`).

Evidence:
- backend/apps/projects/chaos_reporting.py
- backend/apps/intelligence/models.py
- frontend/src/pages/ChaosExperimentReportPage.tsx

Execution flow:
Inspected all models and frontend report pages; no diagnostic correctness feedback mechanism exists.

Runtime verification:
Confirmed by static inspection.

Limitations:
Diagnostic rules and future `Noir-Diagnose` models cannot learn from engineer feedback.

Missing components:
`DiagnosticFeedback` model, API endpoint, and UI thumbs-up/down/relabel controls.

Dependencies:
`FaultInjection`, `ExecutionDecision`.

Recommended next action:
Add diagnostic feedback persistence on `FaultInjection` reports and `ExecutionDecision`s.

### F18 — Diagnosis integration with regression generation

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`TestDraftView` reads `criteria` and `hypothesis.observed_behavior` from `generate_experiment_report(fault)` and ignores `root_cause_indicators` and `AnomalyEvent`s.

Evidence:
- backend/apps/projects/regression_drafts.py:114-149 (`TestDraftView.post`)
- backend/apps/intelligence/templates.py:116-153

Execution flow:
`TestDraftView` maps only `fault_type` and `criteria[index]`, never consulting `RootCauseIndicator` output.

Runtime verification:
Confirmed by static inspection.

Limitations:
Generated regression drafts do not target the diagnosed root cause specifically.

Missing components:
Inject diagnosed root cause and failing component context into draft templates.

Dependencies:
`TestDraftView`, `RootCauseIndicator`.

Recommended next action:
Include `root_cause_indicators` in `TestDraftView` draft `evidence` and `setup`.

### F19 — Diagnosis model evaluation

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No `Noir-Diagnose` model exists, and there is no evaluation suite measuring root-cause accuracy, precision, or top-k recall.

Evidence:
- backend/apps/ml_models/
- backend/apps/projects/test_report_engine.py (checks deterministic rule outputs only)

Execution flow:
Inspected `ml_models/` and test files.

Runtime verification:
Confirmed by static inspection.

Limitations:
Rule-based `RootCauseIndicator` accuracy against ground-truth defects is unmeasured.

Missing components:
Benchmark evaluation of diagnostic accuracy against `LabExperimentRun` `failure_class` ground truth.

Dependencies:
`Noir-Diagnose`, `LabDatasetVersion`.

Recommended next action:
Evaluate any future `Noir-Diagnose` model on held-out `LabDatasetVersion` `failure_class` splits.

### Category G — Noir-Plan: Intelligent experiment planning

### G01 — Dedicated Noir-Plan model or equivalent functionality

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Deterministic rule-based intelligence

Description:
`Capability.NOIR_PLAN` in `intelligence/contracts.py` is mapped to `DeterministicUnavailableProvider` (no ML model); deterministic rule-based equivalents exist in `ExperimentRecommendationsView` (`recommend_chaos_experiments`) and `campaigns/strategies.py`.

Evidence:
- backend/apps/intelligence/contracts.py:16 (`NOIR_PLAN = 'Noir-Plan'`) 
- backend/apps/projects/experiment_recommendations.py:113-154
- backend/apps/intelligence/templates.py:298-368
- backend/apps/campaigns/strategies.py:1-164

Execution flow:
`ExperimentRecommendationsView` explicitly reports `engine_mode: 'deterministic_local_policy'`, `ml_model_available: False`, and ranks untested/failed fault types.

Runtime verification:
Passed in `test_ai_recommendations.py` and `campaigns/tests.py`.

Limitations:
No learned `Noir-Plan` ML model or value-of-information planner exists.

Missing components:
Trained or utility-based `Noir-Plan` prioritization model.

Dependencies:
`ExperimentRecommendationsView`, `apps.campaigns.strategies`.

Recommended next action:
Add historical risk/failure weighting and cost estimation to `recommend_chaos_experiments`.

### G02 — Recommendation of the next reliability experiment

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`POST /api/project/<id>/experiment-recommendations/` returns prioritized next chaos experiment proposals without auto-queuing them.

Evidence:
- backend/apps/projects/experiment_recommendations.py:113-154
- backend/apps/intelligence/templates.py:298-368
- frontend/src/components/FaultInjectionPanel.tsx:850-900
- backend/apps/projects/test_ai_recommendations.py

Execution flow:
Inspects project's past `FaultInjection` reports (`completed`, `failed`, `running`) and returns ordered candidate experiments with `target`, `fault_type`, `duration`, `parameters`, and `rationale`.

Runtime verification:
Passed in `test_ai_recommendations.py` (`manage.py test apps`).

Limitations:
Does not consider `LabExperimentRun`, `TestingCampaign` results, or `AnomalyEvent`s.

Missing components:
Incorporate `TestingCampaign` and `AnomalyEvent` history into experiment recommendations.

Dependencies:
`FaultInjection`, `chaos_reporting.py`.

Recommended next action:
Feed `AnomalyEvent` and `TestRun` failure history into `recommend_chaos_experiments`.

### G03 — Experiment recommendations based on previous results

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`recommend_chaos_experiments` evaluates prior `FaultInjection` outcomes (`VIOLATED`, `PARTIALLY VALIDATED`, `INCONCLUSIVE`, or unrecovered) to rank follow-up verification runs.

Evidence:
- backend/apps/intelligence/templates.py:310-365
- backend/apps/projects/experiment_recommendations.py:113-140

Execution flow:
Assigns tier `0` to untested fault types, tier `1` to fault types with prior gaps/failures, tier `2` to validated ones, sorted by `(tier, run_count, -latest_id)`.

Runtime verification:
Passed in `test_ai_recommendations.py`.

Limitations:
Only considers `FaultInjection` history, not `RegressionExecution` or `TestingCampaign` results.

Missing components:
Cross-link `RegressionExecution` and `AnomalyEvent` outcomes.

Dependencies:
`FaultInjection`, `generate_experiment_report`.

Recommended next action:
Incorporate `RegressionExecution` failures into recommendation tiering.

### G04 — Recommendations based on historical failures

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`recommend_chaos_experiments` uses prior `FaultInjection` gaps/failures, and `pr_selection.py` ranks PR tests by 30-day `TestCaseResult` failure counts; **neither** uses `Noir-Predict` failure risk or cross-project failure priors.

Evidence:
- backend/apps/intelligence/templates.py:320-355
- backend/apps/projects/pr_selection.py:125-145

Execution flow:
Checks prior failed/unrecovered `FaultInjection` records for chaos experiments and 30-day failure frequency for PR tests.

Runtime verification:
Passed in `test_ai_recommendations.py` and `test_case_history.py`.

Limitations:
Ignores `Noir-Predict` failure probabilities when ranking experiments.

Missing components:
Use `Noir-Predict` risk scores to rank high-risk experiments first.

Dependencies:
`FaultInjection`, `TestCaseResult`.

Recommended next action:
Combine historical failure counts with `Noir-Predict` risk estimates.

### G05 — Identification of untested fault scenarios

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Tier `0` in `recommend_chaos_experiments` explicitly identifies fault types from the 6 supported fault types (`container_stop`, `container_restart`, `network_delay`, `network_loss`, `cpu_stress`, `memory_stress`) that have zero completed runs on the project.

Evidence:
- backend/apps/intelligence/templates.py:305-345

Execution flow:
Compares project's completed `FaultInjection` `fault_type` set against the 6-type catalog and places untested types first.

Runtime verification:
Passed in `test_ai_recommendations.py`.

Limitations:
Checks coverage per `fault_type` globally for the project, not per container/service target or parameter range.

Missing components:
Per-container/per-service fault coverage matrix.

Dependencies:
`FaultInjection`, `templates.py`.

Recommended next action:
Compute untested `(target_container, fault_type)` pairs using `ProjectProfile.docker_containers`.

### G06 — Reliability coverage gap detection

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Detects untested fault types, recovery-validation gaps (`INCONCLUSIVE` / unrecovered), and unmatched changed files in PR selection (`full_suite_required=True`).

Evidence:
- backend/apps/intelligence/templates.py:298-368
- backend/apps/projects/pr_selection.py:145-160

Execution flow:
`recommend_chaos_experiments` tags `coverage_gap` and `recovery_gap`; `pr_selection` flags `unmatched` changed files.

Runtime verification:
Passed in `test_ai_recommendations.py` and `test_case_history.py`.

Limitations:
Does not analyze endpoint/route coverage from `Lynx` profile or OpenTelemetry traces.

Missing components:
Service/endpoint-level reliability coverage map.

Dependencies:
`FaultInjection`, `PullRequestTestSelection`.

Recommended next action:
Map project endpoints/containers to chaos coverage matrices.

### G07 — Risk-based experiment prioritization

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Deterministic rule-based intelligence

Description:
Prioritizes chaos experiments by fixed tier `(untested -> gap -> validated)` and PR tests by 30-day failure count, **but** lacks true risk modeling (blast radius x failure likelihood) or `Noir-Predict` integration in `campaigns/strategies.py`.

Evidence:
- backend/apps/intelligence/templates.py:335-365
- backend/apps/campaigns/strategies.py:1-164 (docstring notes future ML prioritization; sorts only by `mandatory` / `order_index`)
- backend/apps/projects/pr_selection.py:135-145

Execution flow:
Fixed heuristic sorting without ML risk scores or criticality weights.

Runtime verification:
Passed in `test_ai_recommendations.py` and `campaigns/tests.py`.

Limitations:
Campaign strategies do not prioritize high-risk tests via `Noir-Predict`.

Missing components:
ML risk-weighted campaign item ordering.

Dependencies:
`strategies.py`, `templates.py`.

Recommended next action:
Implement risk-based prioritization strategy in `campaigns/strategies.py` using `NoirPredictPredictor`.

### G08 — Selection of fault types

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`recommend_chaos_experiments` selects specific `fault_type`s from the 6 supported types, and `breakpoint_campaign.py` selects `network_delay` + `workers`.

Evidence:
- backend/apps/intelligence/templates.py:298-368
- noir-lab/breakpoint_campaign.py:45-55

Execution flow:
Outputs concrete `fault_type` choices in recommendation payloads.

Runtime verification:
Passed in `test_ai_recommendations.py`.

Limitations:
Only chooses from the 6 predefined fault types.

Missing components:
Support dependency/DB/application-level fault types in real projects.

Dependencies:
`templates.py`.

Recommended next action:
Align real project fault catalog with Noir Lab scenario catalog.

### G09 — Selection of fault intensity

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (rule-based + numerical search)

Description:
`recommend_chaos_experiments` proposes fixed default intensities (`latency_ms=250`, `loss_percent=10`, `workers=2`, `memory_mb=128`), while `breakpoint_campaign.py` dynamically selects `delay_ms` via linear interpolation/midpoint search.

Evidence:
- backend/apps/intelligence/templates.py:275-296 (`_default_parameters`)
- noir-lab/breakpoint_campaign.py:79-99

Execution flow:
Chaos recommendations use static safe defaults; Noir Lab breakpoint planner adapts `delay_ms` over `[0, max_delay_ms]`.

Runtime verification:
Passed in `test_ai_recommendations.py` and `lab/tests.py`.

Limitations:
Real-project `ExperimentRecommendationsView` never adapts intensity based on prior passing/failing intensities.

Missing components:
Intensity adaptation for real-app `FaultInjection` experiments.

Dependencies:
`templates.py`, `breakpoint_campaign.py`.

Recommended next action:
Adapt recommended fault intensity upward/downward based on prior project fault results.

### G10 — Selection of fault duration

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Deterministic rule-based intelligence

Description:
`ExperimentRecommendationsView` emits a fixed default duration (`15` seconds, bounded `5..60` via serializer), rather than computing duration from steady-state sample requirements or RTO.

Evidence:
- backend/apps/intelligence/templates.py:348 (`duration=15`)
- backend/apps/projects/experiment_recommendations.py:16-18

Execution flow:
Returns static `duration: 15` (within request/serializer bounds).

Runtime verification:
Passed in `test_ai_recommendations.py`.

Limitations:
Does not size fault duration to achieve P95/P99 statistical sample gates (`>=10`/`>=20` probes).

Missing components:
Sample-count-aware fault duration sizing.

Dependencies:
`templates.py`, `chaos_reporting.py` (`MIN_SAMPLES_P95=10`).

Recommended next action:
Size recommended `duration` to guarantee enough probe samples for P95/P99 gating.

### G11 — Selection of affected services or dependencies

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Deterministic rule-based intelligence

Description:
`ExperimentRecommendationsView` picks a target container from `ProjectProfile.docker_containers` (falling back to caller-supplied `target` or `'app'`), without dependency-graph awareness.

Evidence:
- backend/apps/projects/experiment_recommendations.py:120-135

Execution flow:
Selects the first discovered container name or caller target.

Runtime verification:
Passed in `test_ai_recommendations.py`.

Limitations:
No service topology or critical-path dependency ranking.

Missing components:
Service dependency graph discovery (`Lynx` / Docker Compose `depends_on`) for target selection.

Dependencies:
`ProjectProfile.docker_containers`, `cli/internal/detector/docker_detector.go`.

Recommended next action:
Use `docker-compose` `depends_on` metadata to target critical downstream services.

### G12 — Selection of combined fault scenarios

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Numerical search and optimization

Description:
Only `noir-lab/breakpoint_campaign.py` selects combined `(delay_ms, workers)` experiments and delay-only controls; `ExperimentRecommendationsView` and `TestingCampaign` only select single faults.

Evidence:
- noir-lab/breakpoint_campaign.py:45-110
- backend/apps/intelligence/templates.py:298-368

Execution flow:
Breakpoint campaign pairs fixed `workers` with searched `delay_ms`.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py`.

Limitations:
Not supported for real `FaultInjection` recommendations or `TestingCampaign`s.

Missing components:
Multi-fault scenario selection in `ExperimentRecommendationsView` and `CampaignSafetyEngine`.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Allow safe opt-in multi-fault selection in `Noir-Plan`.

### G13 — Experiment cost estimation

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No experiment cost model (estimated runtime, attempt cost, or blast-radius cost) exists in `ExperimentRecommendationsView` or `TestingCampaign` (though `AdaptivePolicySimulator` reports attempts saved retrospectively).

Evidence:
- backend/apps/projects/experiment_recommendations.py
- backend/apps/campaigns/budget.py

Execution flow:
Neither chaos recommendation nor campaign planning estimates expected execution duration or resource cost before running.

Runtime verification:
Confirmed by static inspection.

Limitations:
Cannot trade off reliability information gain against execution cost.

Missing components:
Pre-run cost/duration estimator using historical `duration_ms`.

Dependencies:
`ExecutionTelemetrySummary`, `ExecutionBudgetManager`.

Recommended next action:
Estimate expected campaign runtime and attempt budget from historical run durations.

### G14 — Experiment budget enforcement

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`ExecutionBudgetManager` atomically enforces `max_total_attempts`, `max_attempts_per_test`, `max_duration_seconds`, `max_concurrency`, and `max_infra_retries`, while `breakpoint_campaign.py` bounds grid search to `<= 41` grid points + 1 control.

Evidence:
- backend/apps/campaigns/budget.py:28-176
- backend/apps/campaigns/safety.py:85-100
- noir-lab/breakpoint_campaign.py:79-110
- docs/lab-breakpoint-campaigns.md:40

Execution flow:
`reserve_attempt` locks rows with `select_for_update()`; `handle_deadline_if_expired` marks `TIMED_OUT`.

Runtime verification:
Passed in `campaigns/tests.py` and `lab/tests.py`.

Limitations:
Manual `FaultInjection` queue has only a concurrency limit (`max 1` queued/running or user-specified), no per-project daily fault budget.

Missing components:
Time-window budget caps on manual `FaultInjection`.

Dependencies:
`ExecutionBudgetManager`, `CampaignSafetyEngine`.

Recommended next action:
Add configurable daily/hourly chaos budget quotas.

### G15 — Recommendation explanations

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`ExperimentRecommendationsView` returns human-readable `rationale` and `expected_signal` per proposal; `pr_selection.py` returns `rationale` + `explanation`; `breakpoint_campaign.py` records `reason` per step.

Evidence:
- backend/apps/intelligence/templates.py:345-365
- backend/apps/projects/pr_selection.py:150-165
- noir-lab/breakpoint_campaign.py:67,72,88,92,102

Execution flow:
Every planned/recommended item includes an explicit deterministic reason string.

Runtime verification:
Passed in `test_ai_recommendations.py`, `test_case_history.py`, `lab/tests.py`.

Limitations:
Explanation strings are template-filled deterministic explanations.

Missing components:
None.

Dependencies:
`templates.py`, `pr_selection.py`, `breakpoint_campaign.py`.

Recommended next action:
Surface step `reason` strings in a dedicated frontend Breakpoint Campaign viewer.

### G16 — Safety-aware experiment planning

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
`CampaignSafetyEngine` blocks production unless explicitly authorized, enforces `DEFAULT_ALLOWED_ENVIRONMENTS`, intensity/parameter bounds, target registration, and single-fault-per-target blast-radius limits; `ExperimentRecommendationsView` never auto-queues faults.

Evidence:
- backend/apps/campaigns/safety.py:25-219 (`CampaignSafetyEngine`)
- backend/apps/projects/experiment_recommendations.py:147
- backend/apps/lab/runner.py:101-102 (blocks `'prod'`)

Execution flow:
Safety checks run at campaign validation, start, and before every single dispatch.

Runtime verification:
Passed in `campaigns/tests.py` and `test_ai_recommendations.py`.

Limitations:
Manual `FaultInjection` endpoint uses simpler serializer validation (`projects/serializers.py`) rather than `CampaignSafetyEngine`.

Missing components:
Unify manual `FaultInjection` bounds with `CampaignSafetyEngine`.

Dependencies:
`CampaignSafetyEngine`, `LabExperimentRunner`.

Recommended next action:
Share parameter/environment safety limits across manual `FaultInjection` and `TestingCampaign`.

### G17 — Automatic experiment sequencing

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (rule-based + numerical search)

Description:
`TestingCampaign` sequences pre-selected `CampaignTestItem`s via 5 strategies (`sequential`, `controlled_parallel`, `fixed_budget`, `stop_on_failure`, `full_suite`), and `breakpoint_campaign.py` sequences grid points dynamically; **however**, campaigns do not dynamically generate or insert new chaos experiments mid-campaign.

Evidence:
- backend/apps/campaigns/strategies.py:9-164
- backend/apps/campaigns/coordinator.py:450-580
- noir-lab/breakpoint_campaign.py:79-105

Execution flow:
Campaign coordinator picks the next eligible `CampaignTestItem` via `get_strategy(campaign.strategy).select_next_item(...)`.

Runtime verification:
Passed in `campaigns/tests.py` and `lab/tests.py`.

Limitations:
Static test item list fixed at campaign creation (`TestingCampaign` cannot spawn new experiments during run).

Missing components:
Dynamic mid-campaign experiment insertion (`NEXT_TEST` / `RUN_DIAGNOSTIC_TEST`).

Dependencies:
`CampaignOrchestrator`, `strategies.py`.

Recommended next action:
Allow campaigns to dynamically append follow-up diagnostic items.

### G18 — Adaptation of plans to newly observed results

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (numerical search + ML/statistical early stop)

Description:
`breakpoint_campaign.py` adapts the next `delay_ms` based on observed latencies and stops early on baseline/recovery/inconsistency; `TestingCampaign` adapts item repetition counts via `StopOnFailureStrategy` and `AdaptiveDecisionArbiter` (`STOP_SUFFICIENT_EVIDENCE`). **Not implemented** for general chaos planning (`ExperimentRecommendationsView` is stateless per request).

Evidence:
- noir-lab/breakpoint_campaign.py:79-100
- backend/apps/campaigns/strategies.py:125-145
- backend/apps/campaigns/coordinator.py:883-923

Execution flow:
Breakpoint search narrows `[left, right]` from observed latencies; campaigns short-circuit on failure or sufficient low-risk evidence.

Runtime verification:
Passed in `campaigns/tests.py`, `ml_models/tests.py`, `lab/tests.py`.

Limitations:
Does not dynamically choose a *different* next fault type or parameter outside `breakpoint_campaign.py`.

Missing components:
Online Bayesian/bandit or active-learning experiment planner (`Noir-Plan`).

Dependencies:
`breakpoint_campaign.py`, `AdaptiveDecisionArbiter`.

Recommended next action:
Extend adaptive parameter search to real-app campaigns.

### Category H — Intelligent test recommendation and selection

### H01 — Test recommendation based on Git changes

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`noir recommend --base <rev>` computes changed files via `git diff` and `POST /api/project/<id>/test-selection/` returns matching mapped tests plus unmatched indicators.

Evidence:
- cli/cmd/recommend.go:31-73
- backend/apps/projects/pr_selection.py:106-169 (`PullRequestTestSelectionView`)
- backend/apps/projects/test_case_history.py

Execution flow:
CLI extracts `git diff --name-only --no-renames -z <base>...<head>`, reads `noir.test-map.json`, and posts to backend.

Runtime verification:
Backend selection logic passed in `test_case_history.py` (`manage.py test apps`).

Limitations:
Requires manual `noir.test-map.json` glob configuration and pre-existing `TestCaseResult` rows for every mapped `test_id`.

Missing components:
Automatic code-to-test mapping without manual `noir.test-map.json`.

Dependencies:
Git CLI, `noir.test-map.json`, `TestCaseResult`.

Recommended next action:
Allow unexecuted/new test IDs in `noir.test-map.json` (currently rejected with 400).

### H02 — Pull request-based test selection

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`PullRequestTestSelection` persists selections keyed uniquely by `(project, head_commit, environment)` and evaluates retrospective `missed_failures` / `estimated_runtime_saved_percent` when head-commit JUnit results arrive.

Evidence:
- backend/apps/projects/models.py:125-142 (`PullRequestTestSelection`)
- backend/apps/projects/pr_selection.py:60-169
- frontend/src/components/PullRequestTests.tsx:1-135

Execution flow:
Stores `base_commit`, `head_commit`, `changed_files`, `selected_test_ids`, `full_suite_required`, and `rationale`.

Runtime verification:
Passed in `test_case_history.py`.

Limitations:
Does not integrate with GitHub/GitLab PR APIs directly; relies on CLI invocation.

Missing components:
GitHub Action / PR status comment integration.

Dependencies:
`PullRequestTestSelection`, `cli/cmd/recommend.go`.

Recommended next action:
Add a GitHub Actions workflow step running `noir recommend` on pull requests.

### H03 — Git commit analysis

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Conventional software automation

Description:
`noir recommend` resolves `base^{commit}`, `HEAD`, and `git diff` file paths (`cli/cmd/recommend.go:42-60`), and `noir regression` / `noir campaign` record `commit` and `dirty` state, **but** no commit-message, AST, or blame/churn risk analysis is performed.

Evidence:
- cli/cmd/recommend.go:42-60
- cli/cmd/regression.go:330-355
- backend/apps/projects/pr_selection.py:20-35

Execution flow:
Uses `git rev-parse` and `git diff --name-only` only.

Runtime verification:
Backend validation of commit SHAs tested in `test_case_history.py`; `cli/cmd/recommend.go` has no Go unit tests.

Limitations:
No AST/import dependency analysis or commit-risk scoring.

Missing components:
Go unit tests for `cli/cmd/recommend.go` and commit churn/author-risk features.

Dependencies:
`git` binary.

Recommended next action:
Add unit tests for `recommend.go` and handle empty diff gracefully instead of erroring.

### H04 — Changed file analysis

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`pr_selection.py` validates repo-relative changed file paths (`1..500`), matches each against `noir.test-map.json` glob patterns (`fnmatchcase`), and isolates `unmatched` files.

Evidence:
- backend/apps/projects/pr_selection.py:22-58,120-155

Execution flow:
Iterates `changed_files` against glob rules; unmatched files trigger `full_suite_required=True`.

Runtime verification:
Passed in `test_case_history.py`.

Limitations:
Glob matching only; no static import-graph or symbol-level impact analysis.

Missing components:
AST/import-graph impact analysis.

Dependencies:
`fnmatch.fnmatchcase`, `noir.test-map.json`.

Recommended next action:
Add Python/Go/TS import-graph discovery fallback for unmapped files.

### H05 — Mapping between source code and regression tests

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Conventional software automation

Description:
Mapping relies entirely on a manually maintained `noir.test-map.json` file mapping path globs to `test_id`s already present in `TestCaseResult`.

Evidence:
- cli/cmd/recommend.go:35-40 (`noir.test-map.json`)
- backend/apps/projects/pr_selection.py:36-50,115-118

Execution flow:
Reads local JSON map and validates every `test_id` exists in project JUnit `TestCaseResult`s.

Runtime verification:
Passed in `test_case_history.py`.

Limitations:
Does not automatically discover or infer source-to-test mappings (or link `ApprovedRegressionTest` files to source modules).

Missing components:
Automated source-to-test mapping via coverage traces or static imports.

Dependencies:
`noir.test-map.json`, `TestCaseResult`.

Recommended next action:
Support coverage-derived mapping generation and allow mapping newly added test IDs.

### H06 — Automatic test inventory discovery

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`cli/internal/detector/test_detector.go` automatically discovers test files and test runners across 7 ecosystems (Python, JS/TS, Go, Rust, Java, PHP, Ruby) for `noir test`/`noir run`, **but** does not enumerate individual test-case IDs for `noir recommend` (which relies on prior JUnit `TestCaseResult` rows + `noir.test-map.json`).

Evidence:
- cli/internal/detector/test_detector.go:1-407 (`FindTestFiles`)
- cli/internal/detector/test_detector_test.go (4 tests)
- backend/apps/projects/pr_selection.py:115-118

Execution flow:
`FindTestFiles` scans files matching framework test naming conventions.

Runtime verification:
Passed in `make -C cli test` (`test_detector_test.go`).

Limitations:
No automated individual test-case ID extraction (`pytest --collect-only` / `go test -list`) feeding `pr_selection.py`.

Missing components:
Test-case level inventory discovery (`--collect-only`) synced to backend.

Dependencies:
`test_detector.go`.

Recommended next action:
Sync collected test-case IDs on `noir sync` so `pr_selection.py` knows about unrun tests.

### H07 — Historical failure-based test selection

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`PullRequestTestSelectionView.post` queries 30-day clean (`dirty=False`) `TestCaseResult` failures in the target environment and sorts selected tests by descending historical failure count.

Evidence:
- backend/apps/projects/pr_selection.py:125-145

Execution flow:
Counts failures over the last 30 days in `TestCaseResult` and sorts `selected_test_ids` by `(-failures.get(tid, 0), tid)`.

Runtime verification:
Passed in `test_case_history.py`.

Limitations:
Only orders matched tests; does not add historically flaky/failing tests outside `test_map` matches.

Missing components:
Option to always include top-N high-failure/flaky tests regardless of file globs.

Dependencies:
`TestCaseResult`, `PullRequestTestSelection`.

Recommended next action:
Include high-frequency flaky/failing regression tests as risk guardrails.

### H08 — Dependency-aware test selection

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
Selection uses static file-path globs in `noir.test-map.json` only; there is no AST, call-graph, package-dependency, or microservice dependency-aware test selection.

Evidence:
- backend/apps/projects/pr_selection.py:120-160
- cli/cmd/recommend.go:35-65

Execution flow:
Inspected `pr_selection.py` and `recommend.go`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Indirect/transitive dependency breakages are missed unless manually encoded in `noir.test-map.json`.

Missing components:
Import/dependency graph analysis (`python`, `go`, `ts`) for transitive selection.

Dependencies:
`Lynx`, `noir.test-map.json`.

Recommended next action:
Build language import-graph analyzer in `cli/internal/lynx/`.

### H09 — Risk-based test prioritization

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Deterministic rule-based intelligence

Description:
Ranks selected PR tests by 30-day failure count (`pr_selection.py`), and `FullSuiteStrategy` puts `mandatory=True` items first (`campaigns/strategies.py:146-164`), without ML failure-probability prioritization (`Noir-Predict`).

Evidence:
- backend/apps/projects/pr_selection.py:135-145
- backend/apps/campaigns/strategies.py:146-164

Execution flow:
Heuristic sort by historical failure count or mandatory flag.

Runtime verification:
Passed in `test_case_history.py` and `campaigns/tests.py`.

Limitations:
Does not score PR tests with `Noir-Predict`.

Missing components:
Integrate `Noir-Predict` risk scoring into PR and campaign test ordering.

Dependencies:
`pr_selection.py`, `strategies.py`, `NoirPredictPredictor`.

Recommended next action:
Rank campaign/PR test lists using `NoirPredictPredictor` probabilities when available.

### H10 — Ranking of recommended regression tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`PullRequestTestSelection.selected_test_ids` is persisted and returned as an ordered list ranked by `(-failure_count, test_id)`, and `ExperimentRecommendationsView` returns ranked chaos proposals.

Evidence:
- backend/apps/projects/pr_selection.py:135-145
- backend/apps/intelligence/templates.py:335-365

Execution flow:
Orders selected tests deterministically and documents rank rationale per item.

Runtime verification:
Passed in `test_case_history.py` and `test_ai_recommendations.py`.

Limitations:
Tie-breaking is purely alphabetical (`test_id`).

Missing components:
Duration-weighted / failure-density ranking.

Dependencies:
`PullRequestTestSelection`.

Recommended next action:
Incorporate recent failure recency and test execution duration in ranking.

### H11 — Explanation of each recommendation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Each selected test includes `rationale` (matched `changed_files` + 30-day `failures` count) and a human-readable `explanation` via `build_pr_selection_explanation` (`intelligence/reporting.py:165-187`).

Evidence:
- backend/apps/projects/pr_selection.py:148-165
- backend/apps/intelligence/reporting.py:165-187
- frontend/src/components/PullRequestTests.tsx:40-115

Execution flow:
Builds per-test `rationale` dictionary and summary `explanation` text.

Runtime verification:
Passed in `test_case_history.py`.

Limitations:
Frontend `PullRequestTests.tsx:55-56` candidate fetch lacks `.ok` check and `.catch()`.

Missing components:
Error handling fix in `PullRequestTests.tsx`.

Dependencies:
`build_pr_selection_explanation`, `PullRequestTests.tsx`.

Recommended next action:
Add `.ok` and `.catch()` handling to `PullRequestTests.tsx`.

### H12 — Execution of recommended test subsets

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`noir recommend` only prints JSON to stdout (`recommend.go:65-66`) and does not invoke `pytest`, `noir test`, or `noir campaign` to run the recommended subset.

Evidence:
- cli/cmd/recommend.go:65-73 (`fmt.Println(string(b))`)
- cli/cmd/test.go (no integration with `recommend`)

Execution flow:
Inspected `recommend.go`, `test.go`, `campaign.go`; no command consumes `selected_test_ids` for execution.

Runtime verification:
Confirmed by static inspection.

Limitations:
Developers or CI scripts must manually parse `noir recommend` JSON and invoke `pytest`.

Missing components:
`noir recommend --run` or `noir test --recommended` execution flag.

Dependencies:
`cli/cmd/recommend.go`, `cli/cmd/test.go`.

Recommended next action:
Add `--run` flag on `noir recommend` to execute selected tests and record results.

### H13 — Measurement of test selection effectiveness

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Statistical prediction

Description:
`selection_payload()` in `pr_selection.py:60-103` retrospectively evaluates `PullRequestTestSelection` against clean `head_commit` `TestCaseResult` rows, reporting `missed_failures`, `predicted_tests_observed`, `total_tests_observed`, and `estimated_runtime_saved_percent`.

Evidence:
- backend/apps/projects/pr_selection.py:60-103 (`selection_payload`)
- frontend/src/components/PullRequestTests.tsx:75-105
- backend/apps/projects/test_case_history.py

Execution flow:
Computes runtime saved percentage from baseline vs selected test durations and verifies whether any unselected test failed on `head_commit`.

Runtime verification:
Passed in `test_case_history.py` (`dev.sqlite3` contains 1 `PullRequestTestSelection` record).

Limitations:
Requires users to subsequently upload full `head_commit` JUnit results via `POST /case-history/junit/`.

Missing components:
Automatic CI upload of head-commit JUnit results.

Dependencies:
`PullRequestTestSelection`, `TestCaseResult`.

Recommended next action:
Auto-report JUnit test outcomes from `noir test` / `noir campaign`.

### H14 — Integration with Git repositories

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Conventional software automation

Description:
CLI invokes local `git rev-parse` / `git diff` / `git status` in `recommend.go`, `regression.go`, and `campaign.go`, **but** backend has no Git webhook, clone, or repository connector.

Evidence:
- cli/cmd/recommend.go:42-60
- cli/cmd/regression.go:330-355
- cli/cmd/campaign.go:112-125
- backend/apps/accounts/services/github.py (OAuth login only)

Execution flow:
All Git inspection runs client-side in the Go CLI.

Runtime verification:
Git checks in `regression.go` and `campaign.go` verified via Go tests (using temp git dirs or mocked helpers); `recommend.go` untested.

Limitations:
No server-side Git repo/commit metadata sync or webhook receiver.

Missing components:
GitHub/GitLab webhook endpoint or CLI commit metadata sync.

Dependencies:
`git` CLI.

Recommended next action:
Add Go unit tests for `recommend.go`.

### H15 — Integration with pull request workflows

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No GitHub/GitLab PR check-run integration, PR webhook, or PR comment publisher exists (backend stores `PullRequestTestSelection` by commit SHA, and frontend renders it).

Evidence:
- .github/workflows/verify.yml:1-30 (does not call `noir recommend`)
- backend/apps/projects/pr_selection.py (no PR number/provider URL fields)

Execution flow:
Inspected `.github/workflows/` and `backend/`; no PR API integration exists.

Runtime verification:
Confirmed by static inspection.

Limitations:
PR authors do not receive automated test-selection comments or PR check annotations.

Missing components:
GitHub Actions PR step running `noir recommend` and posting check summaries.

Dependencies:
GitHub API / CI workflow.

Recommended next action:
Add an example PR workflow calling `noir recommend` and `noir case-history`.

### H16 — CI/CD integration for recommended tests

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
Repo's own `.github/workflows/verify.yml` runs static `manage.py test apps.projects`, `make -C cli test build`, and `npm run lint && npm run build`; no CI pipeline uses `noir recommend` or gates merges on selected tests.

Evidence:
- .github/workflows/verify.yml:1-30
- .github/workflows/deploy-backend-aws.yml:1-110

Execution flow:
Inspected all GitHub workflow files.

Runtime verification:
Confirmed by static inspection.

Limitations:
No CI template or action executes recommended tests.

Missing components:
Reusable GitHub Action / CI script invoking `noir recommend --run`.

Dependencies:
`.github/workflows/`, `cli/cmd/recommend.go`.

Recommended next action:
Publish a CI integration guide/workflow once `noir recommend --run` is implemented.

### Category I — Adaptive execution policy

### I01 — Configurable adaptive execution engine

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (ML + statistical + rule-based)

Description:
`AdaptiveDecisionArbiter` (`ml_models/adaptive_engine.py`) evaluates `AdaptivePolicy` with 4 modes (`FIXED_BUDGET`, `SHADOW`, `STATISTICAL_ADAPTIVE`, `ML_ADAPTIVE`), configurable confidence/risk thresholds, rollout stage, and approved environments.

Evidence:
- backend/apps/ml_models/adaptive_engine.py:15-212
- backend/apps/ml_models/models.py:175-207 (`AdaptivePolicy`)
- backend/apps/ml_models/views.py:271-350
- backend/apps/ml_models/tests.py

Execution flow:
Invoked via `POST /ml/policies/evaluate/` and `CampaignOrchestrator.submit_attempt_result` when `campaign.adaptive_policy` is set.

Runtime verification:
Passed in `ml_models/tests.py` (`dev.sqlite3` holds 1 `ML_ADAPTIVE` policy).

Limitations:
Cannot be selected via `CampaignCreateSerializer` or configured in frontend UI (`ModelRegistryWorkspace` is read-only for policies).

Missing components:
Expose `adaptive_policy` creation/editing UI and `CampaignCreateSerializer` binding.

Dependencies:
`AdaptivePolicy`, `AdaptiveDecisionArbiter`.

Recommended next action:
Wire `AdaptivePolicy` selector into `CampaignCreateSerializer` and `CampaignWorkspace.tsx`.

### I02 — Rule-based risk estimation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
`RuleBasedBaseline` (`baselines.py:114-141`) computes deterministic failure risk scores from `current_error_rate_percent`, `current_timeout_count`, `recent_failure_frequency`, and `current_mean_latency_ms > 150`, alongside `NoirPolicyEngine` hard-stop rules.

Evidence:
- backend/apps/ml_models/baselines.py:114-141 (`RuleBasedBaseline`)
- backend/apps/intelligence/policies.py:16-166 (`NoirPolicyEngine`)

Execution flow:
`RuleBasedBaseline.predict_proba` returns deterministic risk in `[0.02, 0.99]` for baseline benchmarking.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3` (`brier_score=0.01165` on `ds-v2`, `0.031522` on `ds-v3`).

Limitations:
`RuleBasedBaseline` is evaluated against `Noir-Predict` during training rather than used as a runtime mode in `AdaptiveDecisionArbiter` (which uses `STATISTICAL_ADAPTIVE` or `FIXED_BUDGET`).

Missing components:
Optional `RULE_BASED_ADAPTIVE` policy mode if desired.

Dependencies:
`baselines.py`, `NoirPolicyEngine`.

Recommended next action:
Keep `RuleBasedBaseline` as an evaluation benchmark and safety reference.

### I03 — ML-based risk estimation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`AdaptiveDecisionArbiter` calls `NoirPredictPredictor.predict()` (`LogisticRegression` + `PlattCalibrator`) to estimate `p_immediate` and `p_remaining = 1 - (1 - p_immediate)^remaining_budget`.

Evidence:
- backend/apps/ml_models/adaptive_engine.py:115-153
- backend/apps/ml_models/predict_pipeline.py:371-515

Execution flow:
Computes immediate and cumulative remaining-budget failure probabilities on `SHADOW` and `ML_ADAPTIVE` modes.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3` (`16` `AdaptiveDecisionRecord` rows).

Limitations:
Assumes independent attempts when computing `1 - (1 - p_immediate)^remaining_budget` unless `require_state_reset_for_early_stop` is set.

Missing components:
Sequence-correlated multi-step hazard prediction.

Dependencies:
`NoirPredictPredictor`, `AdaptiveDecisionArbiter`.

Recommended next action:
Propagate `require_state_reset_for_early_stop` from campaign runner state.

### I04 — Hybrid rule-based and ML decision-making

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Hybrid (ML + rule-based)

Description:
`AdaptiveDecisionArbiter` enforces deterministic hard-stop precedence (cancellation, safety violation, assertion failure, execution error, budget exhausted, anomaly veto `>= 0.75`, rollout stage, model age, approved env) on top of ML/statistical risk estimates.

Evidence:
- backend/apps/ml_models/adaptive_engine.py:43-174

Execution flow:
Hard safety rules execute first (`L43-60`) and override ML actions (`override_applied=True`) if violated or in `SHADOW`/`SHADOW_ONLY` stages.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
Separate from Phase 7 `NoirPolicyEngine` (which only accepts deterministic `CONTINUE`/`STOP_*` in `noir regression`).

Missing components:
Unify `NoirPolicyEngine` and `AdaptiveDecisionArbiter` cleanly.

Dependencies:
`AdaptiveDecisionArbiter`, `NoirPolicyEngine`, `AnomalyDetector`.

Recommended next action:
Use `AdaptiveDecisionArbiter` as the single policy facade for both campaigns and regression pilot.

### I05 — Dynamic stopping conditions

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (ML + statistical + rule-based)

Description:
`AdaptiveDecisionArbiter` dynamically emits `STOP_SUFFICIENT_EVIDENCE`, `STOP_FAILURE`, `STOP_EXECUTION_ERROR`, `STOP_UNSAFE`, `STOP_CANCELLED`, or `STOP_BUDGET_EXHAUSTED` based on runtime outcomes, anomaly severity, and risk thresholds.

Evidence:
- backend/apps/ml_models/adaptive_engine.py:43-174
- backend/apps/campaigns/coordinator.py:914-922

Execution flow:
Early-stops passing test items once `STOP_SUFFICIENT_EVIDENCE` is authorized.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
Only active in `TestingCampaign` when `adaptive_policy` is attached; disabled in `noir regression --ai-loop`.

Missing components:
Enable in `noir regression` and expose in `CampaignCreateSerializer`.

Dependencies:
`AdaptiveDecisionArbiter`, `CampaignOrchestrator`.

Recommended next action:
Fix `CampaignCreateSerializer` so `ML_ADAPTIVE`/`STATISTICAL_ADAPTIVE` campaigns can be created via API/CLI.

### I06 — Adaptive attempt allocation

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Hybrid (ML + statistical)

Description:
Early stopping saves remaining allocated attempts (`STOP_SUFFICIENT_EVIDENCE`), **but** the engine cannot *increase* attempts dynamically above `max_attempts` or reallocate saved attempts from low-risk tests to high-risk tests.

Evidence:
- backend/apps/ml_models/adaptive_engine.py:92-174
- backend/apps/campaigns/budget.py:28-115

Execution flow:
Only reduces attempts below a pre-allocated fixed upper bound (`max_attempts_per_test`).

Runtime verification:
Passed in `ml_models/tests.py` (`AdaptivePolicySimulator`).

Limitations:
No cross-test budget reallocation (e.g., shifting saved attempts to riskier `CampaignTestItem`s).

Missing components:
Dynamic budget reallocation across campaign items.

Dependencies:
`ExecutionBudgetManager`, `AdaptiveDecisionArbiter`.

Recommended next action:
Support reallocating saved attempts within `max_total_attempts` to high-risk items.

### I07 — Confidence-aware stopping

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Statistical prediction

Description:
`STATISTICAL_ADAPTIVE` computes a time-uniform alpha-spending upper confidence bound `p_upper = 1 - ((1 - confidence_level)/max_attempts)^(1/k)` (`statistical_evidence.py:55-75`), stopping only when `p_upper <= max_acceptable_failure_risk` and `rem_risk <= remaining_budget_risk_threshold`.

Evidence:
- backend/apps/ml_models/statistical_evidence.py:34-114 (`evaluate_statistical_evidence`)
- backend/apps/ml_models/adaptive_engine.py:72-91

Execution flow:
Requires `failures_observed == 0`, `attempts_independent=True`, and `consecutive_passes >= min_attempts` alongside confidence level (default `0.95`).

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
`ML_ADAPTIVE` uses point-estimate `calibrated_probability` rather than a confidence upper bound on the logistic regression prediction.

Missing components:
Upper confidence bound (e.g., delta-method/bootstrap) for `ML_ADAPTIVE` predictions too.

Dependencies:
`statistical_evidence.py`, `AdaptivePolicy`.

Recommended next action:
Add predictive confidence interval checks in `ML_ADAPTIVE` mode.

### I08 — Failure-aware stopping

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Immediate hard stop on first assertion failure (`STOP_FAILURE`) or execution error (`STOP_EXECUTION_ERROR`), plus `StopOnFailureStrategy` halting campaign dispatch when any item fails.

Evidence:
- backend/apps/ml_models/adaptive_engine.py:54-59
- backend/apps/campaigns/strategies.py:125-145 (`StopOnFailureStrategy`)
- backend/apps/intelligence/policies.py:72-92

Execution flow:
Halt rules fire unconditionally before any adaptive logic.

Runtime verification:
Passed in `campaigns/tests.py`, `intelligence/tests.py`, `ml_models/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`AdaptiveDecisionArbiter`, `StopOnFailureStrategy`.

Recommended next action:
Keep unconditional failure-stop precedence.

### I09 — Execution cost reduction

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (ML + statistical)

Description:
Offline dataset simulations and live `AdaptiveDecisionArbiter` skip redundant passing attempts once statistical/ML risk thresholds pass (`37.19%`–`48.75%` attempt savings observed in `dev.sqlite3` & tests).

Evidence:
- backend/apps/ml_models/simulator.py:13-128
- backend/apps/ml_models/tests.py:276-286 (`savings_percent: 48.75`)
- dev.sqlite3 `ml_models_adaptivesimulationresult` (`37.19%` and `40.72%`)

Execution flow:
Measures `baseline_total_attempts - adaptive_total_attempts` across sequence groups.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3`.

Limitations:
Savings in `AdaptivePolicySimulator` are measured on synthetic Lab sequences (`attempts_independent=True` hardcoded at `simulator.py:83`).

Missing components:
Real-world multi-project attempt savings measurement.

Dependencies:
`AdaptivePolicySimulator`, `LabDatasetVersion`.

Recommended next action:
Benchmark savings on real `TelemetryDatasetExport` sequences.

### I10 — Policy simulation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Hybrid (ML + statistical)

Description:
`AdaptivePolicySimulator.simulate_dataset()` replays `LabDatasetVersion` sequences offline (`persist=False`), comparing fixed-budget vs `STATISTICAL_ADAPTIVE` or `ML_ADAPTIVE` and persisting `AdaptiveSimulationResult`.

Evidence:
- backend/apps/ml_models/simulator.py:13-128
- backend/apps/ml_models/views.py:352-375 (`AdaptiveSimulateView`)
- cli/cmd/ml_commands.go:233-260 (`noir policy simulate`)
- frontend/src/components/ModelRegistryWorkspace.tsx:122-143

Execution flow:
Replays each `sequence_group_id` chronologically and records `attempts_saved`, `savings_percent`, `failures_missed`, `missed_failure_rate`, and `passed_acceptance` (`<= 10%`).

Runtime verification:
Passed in `ml_models/tests.py`; `dev.sqlite3` has 2 `AdaptiveSimulationResult` rows (`37.19%` & `40.72%`).

Limitations:
Frontend `ModelRegistryWorkspace.tsx:127-130` omits `'Content-Type': 'application/json'` on `POST .../policies/simulate/` (broken in browser with 415); simulator hardcodes `attempts_independent=True` (`L83`).

Missing components:
Fix `Content-Type` header in `ModelRegistryWorkspace.tsx` and allow simulating `TelemetryDatasetExport`.

Dependencies:
`AdaptivePolicySimulator`, `LabDatasetVersion`.

Recommended next action:
Fix `Content-Type` header in `ModelRegistryWorkspace.tsx`.

### I11 — Policy inspection

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`GET /api/project/<id>/ml/policies/`, `noir policy inspect`, and `ModelRegistryWorkspace.tsx` expose configured `AdaptivePolicy` rows, `AdaptiveDecisionRecord`s, and `AdaptiveSimulationResult`s.

Evidence:
- backend/apps/ml_models/views.py:271-326 (`AdaptivePoliciesView.get`)
- cli/cmd/ml_commands.go:262-278 (`noir policy inspect`)
- frontend/src/components/ModelRegistryWorkspace.tsx:240-290

Execution flow:
Returns policies, last 50 decisions, and last 20 simulations.

Runtime verification:
Passed in `ml_models/tests.py` (`GET /ml/policies/`).

Limitations:
`noir policy inspect` always outputs raw JSON (ignores `--json` flag); `AdaptivePoliciesView.get` omits `approved_environments`, `require_state_reset_for_early_stop`, and `max_model_age_days` in its serialized dict.

Missing components:
Include all `AdaptivePolicy` fields in `AdaptivePoliciesView.get` and add summary table in CLI.

Dependencies:
`AdaptivePoliciesView`.

Recommended next action:
Include `approved_environments` and `max_model_age_days` in `AdaptivePoliciesView.get`.

### I12 — Comparison with fixed-attempt execution

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Statistical prediction

Description:
`AdaptivePolicySimulator` explicitly compares adaptive attempts against `baseline_total_attempts` (full fixed sequence length) on the exact same dataset sequences.

Evidence:
- backend/apps/ml_models/simulator.py:92-108

Execution flow:
Computes `attempts_saved`, `savings_percent`, and `missed_failure_rate` vs full fixed-budget execution.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
Comparison is offline replay on Lab datasets rather than online A/B randomized trials.

Missing components:
Online interleaved shadow/A-B campaign comparison.

Dependencies:
`AdaptivePolicySimulator`.

Recommended next action:
Add shadow-mode counterfactual savings tracking during live `SHADOW` campaigns.

### I13 — Measurement of saved execution attempts

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Statistical prediction

Description:
Persists `baseline_total_attempts`, `adaptive_total_attempts`, `attempts_saved`, and `savings_percent` in `AdaptiveSimulationResult`.

Evidence:
- backend/apps/ml_models/models.py:253-276 (`AdaptiveSimulationResult`)
- backend/apps/ml_models/simulator.py:92-108

Execution flow:
Calculated per offline simulation replay and returned via API/CLI/UI.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3` (`45` saved on DS2; `90` saved on DS3).

Limitations:
Not aggregated live across completed `TestingCampaign`s in `CampaignReport`.

Missing components:
Live `attempts_saved` metric in `CampaignReport`.

Dependencies:
`AdaptiveSimulationResult`, `CampaignReport`.

Recommended next action:
Compute `attempts_saved_vs_max_budget` in `campaigns/reporting.py`.

### I14 — Measurement of missed failures

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Statistical prediction

Description:
`AdaptivePolicySimulator` detects when an early-stopped sequence actually had a later failure (`any(r.labels.assertion_passed is False)` after stop index) and records `failures_missed` and `missed_failure_rate`.

Evidence:
- backend/apps/ml_models/simulator.py:86-107

Execution flow:
Checks remaining sequence steps after `STOP_SUFFICIENT_EVIDENCE` and marks `passed_acceptance = missed_rate <= 0.10`.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3` (`failures_missed: 0` in both rows).

Limitations:
Acceptance threshold `missed_rate <= 0.10` (`10%`) is fairly permissive for critical regression suites.

Missing components:
Configurable stricter `max_missed_failure_rate` (e.g., `<= 0.01` or `0.0`).

Dependencies:
`AdaptivePolicySimulator`.

Recommended next action:
Lower default `missed_rate` acceptance threshold or require `0` missed failures for critical suites.

### I15 — False early-stop analysis

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Statistical prediction

Description:
`AdaptiveSimulationResult` has a `false_early_stops` field (`models.py:265`) and simulator computes `failures_missed` (`simulator.py:90`), **but** `simulator.py:117` hardcodes `false_early_stops=failures_missed` without per-sequence breakdown or root-cause analysis of *why* the model under-predicted failure risk.

Evidence:
- backend/apps/ml_models/models.py:265
- backend/apps/ml_models/simulator.py:86-119 (`false_early_stops=failures_missed`)

Execution flow:
Counts sequences where early stop occurred before a failure; stores aggregate count only.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
No per-sequence false-early-stop diagnostic list (which `sequence_group_id` failed after stop and what `p_immediate` was).

Missing components:
Store detailed false-early-stop cases in `AdaptiveSimulationResult.summary`.

Dependencies:
`AdaptivePolicySimulator`.

Recommended next action:
Record the exact `sequence_group_id` and predicted probability for any false early stop.

### I16 — Policy configuration persistence

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`AdaptivePolicy` persists all risk, confidence, environment, rollout stage, and model-age settings in SQL (`ml_models_adaptivepolicy`).

Evidence:
- backend/apps/ml_models/models.py:175-207 (`AdaptivePolicy`)
- backend/apps/ml_models/views.py:328-350

Execution flow:
Saved per project and linked to `TestingCampaign.adaptive_policy`.

Runtime verification:
Passed in `ml_models/tests.py` (`dev.sqlite3` stores policy `id=1`).

Limitations:
Cannot update existing `AdaptivePolicy` via API (`PATCH` missing) or attach it via `POST /campaigns/`.

Missing components:
`PATCH /ml/policies/<id>/` and `CampaignCreateSerializer.adaptive_policy_id`.

Dependencies:
Django ORM.

Recommended next action:
Add `PATCH`/`DELETE` policy endpoints and campaign serializer binding.

### I17 — Policy versioning

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`AdaptivePolicy` has no `version` field, immutable revision table, or policy-change audit history (unlike `RegisteredModel` and `LabDatasetVersion`), and `AdaptiveDecisionRecord` stores `policy` FK + `mode` without a snapshot of policy thresholds at decision time.

Evidence:
- backend/apps/ml_models/models.py:175-207 (`AdaptivePolicy` has only `created_at`/`updated_at`, no `version`)

Execution flow:
Inspected `ml_models/models.py` and `migrations/0001_initial.py`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Mutating an `AdaptivePolicy` in place would make historical `AdaptiveDecisionRecord` threshold provenance ambiguous.

Missing components:
Immutable versioned `AdaptivePolicy` revisions or threshold snapshot JSON on `AdaptiveDecisionRecord`.

Dependencies:
`AdaptivePolicy`, `AdaptiveDecisionRecord`.

Recommended next action:
Add `version` / immutable snapshots to `AdaptivePolicy`.

### I18 — Decision reproducibility

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`NoirPolicyEngine` and `AdaptiveDecisionArbiter` are deterministic given fixed inputs and `RegisteredModel` artifact, **but** `AdaptiveDecisionRecord` does not store the full input `feature_vector` (unlike `ShadowPredictionRecord`) or policy threshold snapshot.

Evidence:
- backend/apps/intelligence/models.py:29-31 (`observation_contract`, `prediction_contract` persisted)
- backend/apps/ml_models/models.py:210-250 (`AdaptiveDecisionRecord` omits `feature_vector` and policy snapshot)

Execution flow:
`ExecutionDecision` stores full `observation_contract` and `prediction_contract`; `AdaptiveDecisionRecord` stores probabilities and `model_version` but relies on linked `ShadowPredictionRecord` for feature vectors.

Runtime verification:
Passed in `intelligence/tests.py` and `ml_models/tests.py`.

Limitations:
Cannot replay an `AdaptiveDecisionRecord` standalone without joining `ShadowPredictionRecord`.

Missing components:
Store policy threshold snapshot and link `shadow_record` FK on `AdaptiveDecisionRecord`.

Dependencies:
`ExecutionDecision`, `AdaptiveDecisionRecord`, `ShadowPredictionRecord`.

Recommended next action:
Add `policy_snapshot` and `shadow_record` FK to `AdaptiveDecisionRecord`.

### I19 — Safe fallback behavior

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Automatically falls back to `CONTINUE` (fixed budget) when ML model is unavailable, unvalidated, expired (`> max_model_age_days`), unapproved for environment, drifted/quarantined, or overridden by `anomaly_severity >= 0.75` or any execution failure/error.

Evidence:
- backend/apps/ml_models/adaptive_engine.py:43-174
- backend/apps/intelligence/controller.py:124-160

Execution flow:
Explicit fallback paths verified across both engines.

Runtime verification:
Passed in `intelligence/tests.py`, `ml_models/tests.py`, and `campaigns/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`AdaptiveDecisionArbiter`, `NoirPolicyEngine`.

Recommended next action:
Keep fail-safe fallback behavior covered by regression tests.

### I20 — Production policy enforcement

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Enforces `prod` environment protections in `CampaignSafetyEngine` (`production_authorized` + `policy.allow_production`), `NoirPredictPredictor` (blocks non-`ACTIVE` models when `'prod'` in env), and `AdaptivePolicy.approved_environments`, **but** `CampaignCreateSerializer` omits `adaptive_policy` and `AdaptivePolicy` lacks a default prod-block guard on creation.

Evidence:
- backend/apps/campaigns/safety.py:47-63
- backend/apps/ml_models/predict_pipeline.py:458-467
- backend/apps/ml_models/adaptive_engine.py:117-121

Execution flow:
Runtime gates reject unapproved models/policies in production environments.

Runtime verification:
Passed in `campaigns/tests.py` and `ml_models/tests.py`.

Limitations:
`AdaptivePoliciesView.post` allows creating a policy with `approved_environments=['production']` without admin approval, and `CampaignCreateSerializer` doesn't accept `adaptive_policy`.

Missing components:
Admin/maintainer gate for enabling `ML_ADAPTIVE` on production environments.

Dependencies:
`CampaignSafetyEngine`, `AdaptivePolicy`, `NoirPredictPredictor`.

Recommended next action:
Require explicit authorization before adding `'production'` to `AdaptivePolicy.approved_environments`.

### Category J — Noir-Explore: Intelligent breakpoint discovery

### J01 — Dedicated Noir-Explore component or equivalent functionality

Implementation status: PARTIAL
Verification status: VERIFIED_RUNTIME
Maturity level: L2
Intelligence type: Numerical search and optimization

Description:
A standalone in-process breakpoint campaign runner exists in `noir-lab/breakpoint_campaign.py` (with API in `apps/lab/views.py` and CLI in `cli/cmd/lab.go`), **while** `Capability.NOIR_EXPLORE` in `intelligence/contracts.py` remains mapped to `DeterministicUnavailableProvider` (`EXPLORE_FAULT_PARAMETER` gated off).

Evidence:
- noir-lab/breakpoint_campaign.py:1-125 (`run_campaign`)
- backend/apps/lab/views.py:31-63 (`LabBreakpointView`)
- cli/cmd/lab.go:205-238 (`noir lab breakpoint`)
- backend/apps/intelligence/contracts.py:18,49
- docs/lab-breakpoint-campaigns.md:1-72

Execution flow:
`run_campaign()` executes an in-process numerical breakpoint search over Noir Lab `LabApplicationState` (`shop_service.py`). It is NOT a persistent trained ML model and is disconnected from `intelligence.controller`.

Runtime verification:
Executed `python3 noir-lab/breakpoint_campaign.py` (exit 0) and passed `backend/apps/lab/tests.py` (`manage.py test apps`). Note: prebuilt `./cli/noir` binary lacks `breakpoint` subcommand (`go run . lab breakpoint` has it).

Limitations:
Operates strictly on the in-process simulated `LabApplicationState` dependency; prebuilt `cli/noir` binary is stale vs uncommitted `cli/cmd/lab.go`.

Missing components:
Rebuild `cli/noir` binary (`make install`), integrate real-app targets, and wire `Capability.NOIR_EXPLORE` if unifying architecture.

Dependencies:
`noir-lab/applications/shop_service.py`, `backend/apps/lab/`.

Recommended next action:
Rebuild CLI binary and decide whether to promote `Noir-Explore` to real Docker targets.

### J02 — Automatic identification of system breaking points

Implementation status: PARTIAL
Verification status: VERIFIED_RUNTIME
Maturity level: L2
Intelligence type: Numerical search and optimization

Description:
Automatically identifies the exact 10 ms grid transition `(highest_passing_delay_ms, lowest_failing_delay_ms)` for the simulated Noir Lab shop DB dependency (`130 ms` passing / `140 ms` failing under default config).

Evidence:
- noir-lab/breakpoint_campaign.py:79-111
- backend/apps/lab/tests.py:46-58

Execution flow:
Brackets `[0, max_delay_ms]` and narrows until `high['delay_ms'] - low['delay_ms'] == 10`.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` -> `outcome: 'boundary_found'`, `130`/`140` ms.

Limitations:
Identifies breaking points only on the synthetic `LabApplicationState._simulate_dependency` formula, not real deployed applications.

Missing components:
Real HTTP/Docker workload breaking-point detection.

Dependencies:
`breakpoint_campaign.py`, `shop_service.py`.

Recommended next action:
Connect `breakpoint_campaign` planner logic to `LabExperimentRunner` real HTTP server or Docker targets.

### J03 — Fault intensity exploration

Implementation status: PARTIAL
Verification status: VERIFIED_RUNTIME
Maturity level: L2
Intelligence type: Numerical search and optimization

Description:
Explores network delay intensity across `[0, max_delay_ms]` (`10..400` ms in `10` ms steps) while holding CPU `workers` fixed.

Evidence:
- noir-lab/breakpoint_campaign.py:12-21,66-99

Execution flow:
Sweeps `delay_ms` grid indices `[0 .. max_delay_ms // 10]` adaptively.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py`.

Limitations:
Only varies `network_delay` intensity; does not sweep packet loss, memory MB, or CPU workers dynamically.

Missing components:
Adaptive sweep support for other fault intensities (`loss_percent`, `memory_mb`, `workers`).

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Parameterize the 1D planner over arbitrary fault dimensions.

### J04 — Network-delay exploration

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L2
Intelligence type: Numerical search and optimization

Description:
Explores `network_delay` (`10..400` ms, step `10` ms) against `LabApplicationState.apply_fault('network_delay', {'latency_ms': delay})`.

Evidence:
- noir-lab/breakpoint_campaign.py:48-99
- noir-lab/applications/shop_service.py:123-160

Execution flow:
Applies `network_delay` per candidate setting and probes latency.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py`.

Limitations:
Uses modeled `delay_ms * 0.25` formula in `shop_service.py` rather than Linux `tc netem`.

Missing components:
Real `tc netem` exploration on Docker targets.

Dependencies:
`LabApplicationState`.

Recommended next action:
Keep for Lab fixture testing; pair with `cli/internal/faults/executors/network.go` for real containers.

### J05 — CPU pressure exploration

Implementation status: PARTIAL
Verification status: VERIFIED_RUNTIME
Maturity level: L2
Intelligence type: Numerical search and optimization

Description:
Accepts fixed `workers` (`0..4`) representing simulated CPU delay (`25.0 * workers` ms) during combined probes, **but** does not search or vary CPU pressure across steps.

Evidence:
- noir-lab/breakpoint_campaign.py:16,52,66
- noir-lab/applications/shop_service.py:151

Execution flow:
Holds `workers` constant across all steps (except `0` in baseline, `delay_only`, recovery, and final delay-only control).

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` (`workers=1` -> `27.0 ms` CPU-only control).

Limitations:
Does not search across `workers` values or induce real CPU saturation.

Missing components:
Adaptive CPU `workers` search and real `stress-ng` CPU exploration.

Dependencies:
`shop_service.py`.

Recommended next action:
Add CPU-dimension search mode.

### J06 — Memory pressure exploration

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`breakpoint_campaign.py` has no memory-pressure parameter, sweep, or OOM/RSS breakpoint search.

Evidence:
- noir-lab/breakpoint_campaign.py:11-21 (only `variant`, `limit_ms`, `workers`, `max_delay_ms`, `seed`)

Execution flow:
Inspected `breakpoint_campaign.py` and `LabBreakpointView`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Memory pressure breakpoints cannot be explored.

Missing components:
Memory-stress breakpoint search dimension (`memory_mb`).

Dependencies:
`breakpoint_campaign.py`, `shop_service.py` (`memory_stress`).

Recommended next action:
Add `memory_stress` exploration support.

### J07 — Dependency failure exploration

Implementation status: PARTIAL
Verification status: VERIFIED_RUNTIME
Maturity level: L2
Intelligence type: Numerical search and optimization

Description:
Probes the simulated `'db'` dependency inside `LabApplicationState` under degraded delay/CPU settings, **but** does not vary dependency outage rates (`database_unavailability`, `cache_unavailability`) or real external dependencies.

Evidence:
- noir-lab/breakpoint_campaign.py:28-30 (`app._simulate_dependency('db', simulated_workers=cpu)`)
- noir-lab/applications/shop_service.py:138-210

Execution flow:
Calls `_simulate_dependency('db', ...)` directly in-process.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py`.

Limitations:
Only targets the simulated `'db'` dependency in `shop_service.py`.

Missing components:
Support for `cache` / external HTTP dependency failure exploration and real app dependencies.

Dependencies:
`LabApplicationState`.

Recommended next action:
Add target dependency selector (`db`, `cache`, `external`) and error-rate threshold exploration.

### J08 — Numerical prediction of the next experiment setting

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L2
Intelligence type: Numerical search and optimization

Description:
Computes the next `delay_ms` grid candidate via linear interpolation (`reason='linear latency prediction'`) with midpoint fallback (`reason='interval midpoint'`). Explicitly NOT a trained persistent ML model.

Evidence:
- noir-lab/breakpoint_campaign.py:79-99
- docs/lab-breakpoint-campaigns.md:40-44

Execution flow:
Fits secant line across `[low, high]` mean combined latencies, predicts first 10 ms grid step exceeding `limit_ms`, and clamps strictly inside `(left, right)`.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py`: predicted `140 ms` from `(0, 240)` and `130 ms` from `(0, 140)` in 2 search steps.

Limitations:
Per-campaign 1D linear heuristic assuming monotonicity; does not persist or learn across campaigns.

Missing components:
Non-linear/noisy response predictors (e.g., isotonic/GP/stochastic root-finding) for real workloads.

Dependencies:
Python `math` stdlib.

Recommended next action:
Document clearly that this is numerical root-finding, not ML.

### J09 — Linear interpolation or regression-based breakpoint estimation

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L2
Intelligence type: Numerical search and optimization

Description:
Computes two-point secant slope `(latency(high) - latency(low)) / (right - left)` and `left + floor((limit_ms - latency(low)) / slope) + 1`.

Evidence:
- noir-lab/breakpoint_campaign.py:81-94

Execution flow:
Uses linear interpolation between the current bracketing endpoints `low` and `high`.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` (`slope = 2.5 ms/grid`, predicted `14 -> 140 ms`).

Limitations:
Uses 2-endpoint secant interpolation rather than multi-point OLS regression across all observed points.

Missing components:
Multi-point regression or piecewise-linear estimator for noisy measurements.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Consider OLS over all bracket points when noise/variance is present.

### J10 — Endpoint bracketing

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Numerical search and optimization

Description:
Measures `low = 0 ms` (`fixed CPU control`) and `high = max_delay_ms` (`upper bound`) first, halting early if `0 ms` already fails (`control_failed`) or `max_delay_ms` still passes (`no_failure_observed`).

Evidence:
- noir-lab/breakpoint_campaign.py:66-77

Execution flow:
Establishes passing `low` and failing `high` invariant before entering the refinement loop.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py:60-68` (`test_breakpoint_campaign_validates_and_stops`).

Limitations:
Does not automatically expand `max_delay_ms` if `no_failure_observed` occurs.

Missing components:
Optional upper-bound doubling if within safe limit.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Keep strict `[10, 400]` ms upper bound safety.

### J11 — Midpoint or binary-search fallback

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Numerical search and optimization

Description:
Falls back to `(left + right) // 2` (`reason='interval midpoint'`) whenever `slope <= 0` or any `high` trial returned HTTP status `!= 200`.

Evidence:
- noir-lab/breakpoint_campaign.py:86-93

Execution flow:
Safely falls back to binary search on non-positive slopes or error-status failures.

Runtime verification:
Verified by static inspection and `lab/tests.py` (`defective_no_fallback` / status 500 cases).

Limitations:
None in binary-search fallback logic.

Missing components:
None.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Ensure `lab/tests.py` explicitly covers non-positive slope midpoint fallback.

### J12 — Adaptive search-space refinement

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Numerical search and optimization

Description:
Updates `low = point` on pass or `high = point` on fail while clamping `candidate` to `[left + 1, right - 1]`, guaranteeing strict progress until `high - low == 10`.

Evidence:
- noir-lab/breakpoint_campaign.py:93-99

Execution flow:
Maintains strict interior narrowing invariant `left < candidate < right`.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` (`[0, 240] -> [0, 140] -> [130, 140]`).

Limitations:
Assumes monotonicity across `[low, high]`.

Missing components:
Re-check monotonicity if noisy intermittent variants are tested.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Add explicit test coverage for `defective_intermittent_timeout`.

### J13 — Identification of adjacent passing and failing settings

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Numerical search and optimization

Description:
Terminates loop at `high['delay_ms'] - low['delay_ms'] == 10` and outputs `highest_passing_delay_ms` and `lowest_failing_delay_ms`.

Evidence:
- noir-lab/breakpoint_campaign.py:79,105-110

Execution flow:
Returns `130` and `140` ms for the default `healthy_v1` configuration.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py:46-58`.

Limitations:
Fixed `10` ms resolution.

Missing components:
Configurable resolution.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Keep adjacent pair contract.

### J14 — Configurable latency or reliability thresholds

Implementation status: PARTIAL
Verification status: VERIFIED_RUNTIME
Maturity level: L2
Intelligence type: Conventional software automation

Description:
`limit_ms` (`1..500`, default `60`) configures the inclusive maximum passing latency threshold, **but** error-rate/availability/percentile reliability thresholds are not configurable (`status == 200` is hardcoded).

Evidence:
- noir-lab/breakpoint_campaign.py:13,32-33
- backend/apps/lab/views.py:37
- cli/cmd/lab.go:234 (`--limit-ms`)

Execution flow:
Validates `1 <= limit_ms <= 500` and checks `sample['status'] == 200 and sample['latency_ms'] <= limit_ms`.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py`.

Limitations:
Cannot set error-rate %, p95 latency, or throughput SLO thresholds.

Missing components:
Configurable `max_error_rate_percent` and percentile latency thresholds.

Dependencies:
`breakpoint_campaign.py`, `LabBreakpointView`.

Recommended next action:
Add error-rate and percentile threshold options when moving to traffic windows.

### J15 — Configurable search resolution

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
Search resolution is hardcoded to `10 ms` (`STEP_MS = 10` / `// 10` / `* 10`) in `breakpoint_campaign.py`, `views.py`, and `cli/cmd/lab.go`.

Evidence:
- noir-lab/breakpoint_campaign.py:17,79,84,94 (`% 10`, `> 10`, `// 10`, `* 10`)
- backend/apps/lab/views.py:39 (`max_delay_ms % 10 != 0`)

Execution flow:
No `step_ms` or `resolution_ms` parameter exists.

Runtime verification:
Confirmed by static inspection.

Limitations:
Users cannot run coarser (e.g. `25 ms`) or finer (`1 ms`/`5 ms`) searches.

Missing components:
Configurable `step_ms` parameter.

Dependencies:
`breakpoint_campaign.py`, `LabBreakpointView`, `cli/cmd/lab.go`.

Recommended next action:
Parameterize grid step size (`step_ms`, default `10`).

### J16 — Baseline validation before fault injection

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Runs a fresh-fixture baseline probe `probe(app, 0)` before applying `network_delay` in every trial (`baseline_failed` early stop if breached).

Evidence:
- noir-lab/breakpoint_campaign.py:45-47

Execution flow:
Creates fresh `LabApplicationState(variant, seed + trial)` and checks `passes(baseline)` before fault injection.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` (`baseline: 2.0 ms`) and `lab/tests.py:60-68`.

Limitations:
Tests only a single probe call on the in-process fixture.

Missing components:
Multi-sample baseline window for noisy/real targets.

Dependencies:
`LabApplicationState`, `breakpoint_campaign.py`.

Recommended next action:
Keep mandatory baseline gate in real-app exploration.

### J17 — Recovery validation after fault removal

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Clears fault in a `finally:` block (`app.clear_fault()`) and runs `probe(app, 0)` post-clear (`recovery_failed` early stop if breached).

Evidence:
- noir-lab/breakpoint_campaign.py:53-57

Execution flow:
Guarantees `app.clear_fault()` runs even on exception and validates `passes(record['recovery'])`.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` (`recovery: 2.0 ms`) and `lab/tests.py:55,65` (`defective_incomplete_recovery` -> `recovery_failed`).

Limitations:
Single post-clear probe without sustained consecutive recovery streak (unlike `cli/internal/faults/experiment.go`).

Missing components:
Consecutive healthy recovery probes for noisy targets.

Dependencies:
`LabApplicationState.clear_fault`, `breakpoint_campaign.py`.

Recommended next action:
Require multiple consecutive recovery probes when targeting real HTTP apps.

### J18 — Repeated trials using controlled seeds

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Executes 2 independent trials per setting using deterministic seeds `seed` and `seed + 1` on fresh `LabApplicationState` fixtures.

Evidence:
- noir-lab/breakpoint_campaign.py:35-63 (`for trial in range(2)`, `seed + trial`)

Execution flow:
Instantiates isolated `LabApplicationState(variant, seed + trial)` per trial inside `contextlib.closing(...)`.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py`.

Limitations:
Hardcoded to `2` trials (`range(2)`), providing limited statistical power (`docs/lab-breakpoint-campaigns.md:44`).

Missing components:
Configurable `trials_per_setting` (`>= 2`).

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Expose configurable `--trials` flag (default `2`–`5`).

### J19 — Detection of inconsistent trial results

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Tracks `verdicts` across both repeated trials and stops immediately if `verdicts[0] != verdicts[1]`.

Evidence:
- noir-lab/breakpoint_campaign.py:39,59-62 (`if len(set(verdicts)) > 1`)

Execution flow:
Raises `CampaignStop('inconclusive')` when Trial 1 and Trial 2 disagree on pass/fail.

Runtime verification:
Verified via static inspection (`breakpoint_campaign.py:60-62`).

Limitations:
Only checks binary verdict agreement across 2 trials; does not measure latency variance across trials.

Missing components:
Tests specifically asserting `inconclusive` on `defective_intermittent_timeout`.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Add a unit test in `lab/tests.py` triggering `outcome == 'inconclusive'`.

### J20 — Inconclusive result handling

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Emits `outcome: 'inconclusive'` without fabricating boundary fields, and `LabBreakpointView` maps `'inconclusive'` to `TestRun.Status.ERROR`.

Evidence:
- noir-lab/breakpoint_campaign.py:60-62
- backend/apps/lab/views.py:51

Execution flow:
Halts search cleanly on trial disagreement and records partial `steps` evidence.

Runtime verification:
Verified via static inspection (`views.py:51`, `breakpoint_campaign.py:60`).

Limitations:
No retry/expansion of trial count to resolve borderline flakiness.

Missing components:
Optional tie-breaker trials or explicit `inconclusive` UI badge.

Dependencies:
`LabBreakpointView`.

Recommended next action:
Add unit test for `inconclusive` outcome mapping to `TestRun.Status.ERROR`.

### J21 — Early stopping when the baseline fails

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Stops immediately with `outcome: 'baseline_failed'` if `passes(baseline)` is False before fault injection.

Evidence:
- noir-lab/breakpoint_campaign.py:45-47
- backend/apps/lab/tests.py:60-68

Execution flow:
Prevents attributing pre-existing fixture failures to injected faults.

Runtime verification:
Passed in `lab/tests.py` (`test_breakpoint_campaign_validates_and_stops`).

Limitations:
None.

Missing components:
None.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Preserve pre-injection baseline gate.

### J22 — Early stopping when recovery fails

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Stops immediately with `outcome: 'recovery_failed'` if `passes(recovery)` fails after clearing the fault.

Evidence:
- noir-lab/breakpoint_campaign.py:56-57
- backend/apps/lab/tests.py:60-68 (`defective_incomplete_recovery`)

Execution flow:
Aborts further grid points once residual/incomplete recovery is observed.

Runtime verification:
Passed in `lab/tests.py` (`test_breakpoint_campaign_validates_and_stops`).

Limitations:
None.

Missing components:
None.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Preserve post-clear recovery gate.

### J23 — No-failure-observed result handling

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
If `high` (`max_delay_ms`) passes both trials, halts immediately with `outcome: 'no_failure_observed'`, `highest_passing_delay_ms: max_delay_ms`, and maps to `TestRun.Status.PASSED`.

Evidence:
- noir-lab/breakpoint_campaign.py:71-77
- backend/apps/lab/views.py:50-51
- backend/apps/lab/tests.py:60-68

Execution flow:
Avoids unnecessary interior sweep when upper bound passes.

Runtime verification:
Passed in `lab/tests.py` (`test_breakpoint_campaign_validates_and_stops`).

Limitations:
Intermediate settings are not swept (`docs/lab-breakpoint-campaigns.md:55`), assuming monotonicity.

Missing components:
None.

Dependencies:
`breakpoint_campaign.py`, `LabBreakpointView`.

Recommended next action:
Keep explicit `no_failure_observed` note in UI.

### J24 — Detailed evidence for each selected experiment

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Each `steps` entry records `delay_ms`, `workers`, `reason`, `passed`, and both `trials` with raw `baseline`, `delay_only`, `combined`, and `recovery` `{status, latency_ms}` objects.

Evidence:
- noir-lab/breakpoint_campaign.py:35-65
- backend/apps/lab/views.py:58 (`logs=json.dumps(report, indent=2)`)

Execution flow:
Returns full step trace in stdout JSON, API response, and `TestRun.logs`.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py`.

Limitations:
Stores modeled latency floats in `TestRun.logs` JSON text rather than structured `TelemetryObservation` rows.

Missing components:
Optional structured `TelemetryObservation` / `LabExperimentRun` persistence.

Dependencies:
`breakpoint_campaign.py`, `TestRun`.

Recommended next action:
Parse and render `TestRun.logs` JSON cleanly in `TestHistoryAnalytics.tsx`.

### J25 — Explanation of why the next fault setting was selected

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Records explicit `reason` per step: `'fixed CPU control'`, `'upper bound'`, `'linear latency prediction'`, `'interval midpoint'`, `'delay-only control at failing setting'`.

Evidence:
- noir-lab/breakpoint_campaign.py:67,72,88,92,102

Execution flow:
Planner tags each candidate setting with the exact algorithmic selection rule.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py`.

Limitations:
Does not include the numeric slope/intercept values inside `reason`.

Missing components:
Include computed `slope` and predicted float delay in `reason` or metadata.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Log slope and predicted latency value alongside `reason`.

### J26 — Search termination and bounded experiment counts

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Numerical search and optimization

Description:
Clamping `left + 1 <= candidate <= right - 1` guarantees strict interval reduction, bounding a `[0, 400]` ms search to at most 41 grid points + 1 control.

Evidence:
- noir-lab/breakpoint_campaign.py:79,93-95
- docs/lab-breakpoint-campaigns.md:40

Execution flow:
Loop invariant `high - low > 10` with strictly interior `candidate` guarantees finite termination.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` (terminated in 5 steps: 0, 240, 140, 130, 140-control).

Limitations:
None.

Missing components:
None.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Keep strict interior clamping.

### J27 — Standalone breakpoint campaign runner

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Numerical search and optimization

Description:
`python3 noir-lab/breakpoint_campaign.py` runs standalone using only Python stdlib + `shop_service.py` and outputs complete JSON to stdout with no DB side effects.

Evidence:
- noir-lab/breakpoint_campaign.py:1-125
- docs/lab-breakpoint-campaigns.md:7-11

Execution flow:
CLI entrypoint `main()` parses no args (uses defaults `healthy_v1, 60, 1, 240, 42`) and prints JSON.

Runtime verification:
Executed `python3 noir-lab/breakpoint_campaign.py` -> exit code 0, reproduced exact documented values (`27.0`, `37.0`, `59.5`, `62.0`, `130/140`, `requires_combination_in_trials: true`).

Limitations:
`main()` does not accept CLI flags (`--variant`, `--limit-ms`, etc.); only the Go CLI/API parameterize them.

Missing components:
Optional `argparse` flags on `noir-lab/breakpoint_campaign.py`.

Dependencies:
Python 3 stdlib, `noir-lab/applications/shop_service.py`.

Recommended next action:
Add `argparse` flags to `breakpoint_campaign.py` for standalone parameterized runs.

### J28 — Breakpoint campaign CLI command

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Conventional software automation

Description:
`cli/cmd/lab.go:205-238` implements `noir lab breakpoint --variant --limit-ms --workers --max-delay-ms --seed --json`, **but** the working-tree edit is uncommitted and NOT compiled into the existing `./cli/noir` or `~/.local/bin/noir` binaries, and has no Go unit test.

Evidence:
- cli/cmd/lab.go:205-238
- docs/lab-breakpoint-campaigns.md:15-18 (`go run . lab breakpoint ...`)
- Observed `./cli/noir lab --help` lacks `breakpoint`, while `cd cli && go run . lab --help` lists `breakpoint`.

Execution flow:
Sends `POST /api/project/<id>/lab/breakpoint/` with 120s timeout and prints summary or JSON.

Runtime verification:
`cd cli && go run . lab --help` confirmed `breakpoint` registration (exit 0); prebuilt `./cli/noir lab --help` confirmed missing; `intelligence_phases_test.go` does not test `breakpoint`.

Limitations:
Prebuilt binaries are stale; no Go unit test covers `breakpointCmd`.

Missing components:
Rebuild `cli/noir` (`make build`/`make install`) and add Go unit test in `intelligence_phases_test.go`.

Dependencies:
`cli/cmd/lab.go`, `LabBreakpointView`.

Recommended next action:
Commit changes, rebuild CLI binary, and add `breakpoint` test to `cli/cmd/intelligence_phases_test.go`.

### J29 — Breakpoint campaign backend API

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`POST /api/project/<identifier>/lab/breakpoint/` (`LabBreakpointView`) validates inputs (`variant`, `limit_ms`, `workers`, `max_delay_ms`, `seed`), blocks `'prod'` environment? (runs `lab-local`), runs `run_campaign`, saves `TestRun`, and returns HTTP `201` with `run_id` + report.

Evidence:
- backend/apps/lab/views.py:31-63 (`LabBreakpointView`)
- backend/apps/lab/urls.py:14 (`breakpoint/`) 
- backend/apps/lab/tests.py:46-68

Execution flow:
Authenticated project member posts JSON; view invokes `run_campaign()`, persists `TestRun`, and returns `{**report, 'run_id': run.pk}`.

Runtime verification:
Passed in `lab/tests.py` (`manage.py test apps`: `POST /api/project/1/lab/breakpoint/ 201`).

Limitations:
Runs synchronously in HTTP worker thread; no frontend UI in `NoirLabWorkspace.tsx` calls this endpoint.

Missing components:
Frontend breakpoint launcher/viewer in `NoirLabWorkspace.tsx`.

Dependencies:
`LabBreakpointView`, `TestRun`.

Recommended next action:
Add Breakpoint Campaign form and viewer to `NoirLabWorkspace.tsx`.

### J30 — Storage of breakpoint reports in project test-run history

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`LabBreakpointView.post` persists a `TestRun` (`suite_name='Noir Lab breakpoint campaign'`, `environment='lab-local'`, `command='noir lab breakpoint'`, `logs=json.dumps(report, indent=2)`).

Evidence:
- backend/apps/lab/views.py:50-63
- backend/apps/lab/tests.py:56-58

Execution flow:
Maps `no_failure_observed -> PASSED`, `inconclusive -> ERROR`, others (including `boundary_found`) -> `FAILED`, and writes JSON report into `TestRun.logs`.

Runtime verification:
Passed in `lab/tests.py`.

Limitations:
Mapping `boundary_found` (an informational discovery) to `TestRun.Status.FAILED` can conflate expected boundary discovery with regression failures in `TestHistoryAnalytics`; does not create `LabExperimentRun`.

Missing components:
Structured `LabBreakpointReport` model or explicit `TestRun` metadata tagging.

Dependencies:
`TestRun` model.

Recommended next action:
Verify whether `boundary_found` should remain `FAILED` or have dedicated metadata in `TestRun`.

### J31 — Breakpoint report visualization

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No frontend component calls `lab/breakpoint/` or renders breakpoint latency curves, brackets, or `requires_combination_in_trials` controls (`NoirLabWorkspace.tsx` only calls `scenarios`, `datasets`, `campaigns`).

Evidence:
- frontend/src/components/NoirLabWorkspace.tsx:1-226
- frontend/src/components/TestHistoryAnalytics.tsx (renders raw `TestRun.logs` text only)

Execution flow:
Inspected `frontend/src/` — zero references to `breakpoint`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Users can only inspect breakpoint reports as raw JSON in CLI stdout or raw `TestRun.logs` modal.

Missing components:
Interactive latency-vs-delay breakpoint chart and control comparison panel in `NoirLabWorkspace.tsx`.

Dependencies:
`NoirLabWorkspace.tsx`, `Recharts`.

Recommended next action:
Add a Breakpoint Campaign tab/panel in `NoirLabWorkspace.tsx`.

### J32 — Detection or handling of non-monotonic system behavior

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L1
Intelligence type: Numerical search and optimization

Description:
Docs (`docs/lab-breakpoint-campaigns.md:44`) explicitly warn that the search assumes monotonicity, while `breakpoint_campaign.py` only falls back to midpoint if `slope <= 0` and halts as `inconclusive` if 2 repeats disagree — it cannot detect interior non-monotonic spikes or validate monotonicity across skipped grid points.

Evidence:
- noir-lab/breakpoint_campaign.py:59-62,86-93
- docs/lab-breakpoint-campaigns.md:44

Execution flow:
Midpoint fallback handles non-positive endpoint slope; trial disagreement triggers `inconclusive`.

Runtime verification:
Confirmed by static inspection.

Limitations:
An interior failure followed by recovery at `max_delay_ms` produces `no_failure_observed` without sweeping intermediate points.

Missing components:
Multi-probe / multi-point monotonicity checks or adaptive grid sampling.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Optionally sample midpoint even when `max_delay_ms` passes, or flag non-monotonicity.

### J33 — Integration with real deployed applications

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`breakpoint_campaign.py` runs strictly against in-process `LabApplicationState` (`shop_service.py`), never sending real HTTP traffic or faults to deployed applications or Docker containers.

Evidence:
- noir-lab/breakpoint_campaign.py:28-57
- docs/lab-breakpoint-campaigns.md:48-50

Execution flow:
`probe(app, cpu)` calls `app._simulate_dependency('db', simulated_workers=cpu)` directly in Python.

Runtime verification:
Confirmed by inspecting `breakpoint_campaign.py` and executing it.

Limitations:
Cannot find breaking points of real user applications.

Missing components:
Adapter connecting the breakpoint planner to `cli/internal/faults` (`tc netem` + `stress-ng` + HTTP probes).

Dependencies:
`cli/internal/faults/`, `cli/internal/docker/`.

Recommended next action:
Build a real-container breakpoint campaign mode using `cli/internal/faults`.

### J34 — Integration with real infrastructure metrics

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
Latency is returned directly from `LabApplicationState._simulate_dependency` (`2.0 + 25.0 * workers + 0.25 * delay_ms`); no real CPU%, memory RSS, network packet stats, or container cgroup metrics are collected.

Evidence:
- noir-lab/applications/shop_service.py:138-210 (`latency_ms = delay_ms`)
- docs/lab-breakpoint-campaigns.md:48-50

Execution flow:
Observed `latency_ms` equals the exact synthetic formula float (`27.0`, `37.0`, `59.5`, `62.0`).

Runtime verification:
Confirmed by running `python3 noir-lab/breakpoint_campaign.py`.

Limitations:
No real host or container infrastructure telemetry.

Missing components:
Integration with `TelemetryIngestionPipeline` and `docker stats`.

Dependencies:
`apps.telemetry`, `cli/internal/docker`.

Recommended next action:
Ingest real container telemetry when running against real/Dockerized apps.

### J35 — Traffic-window and percentile-based latency measurements

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`breakpoint_campaign.py` sends 1 probe per phase per trial (2 trials = 2 scalar samples) and averages them (`(t0 + t1) / 2`) — no traffic windows or `p95`/`p99` measurements are used (unlike `chaos_reporting.py` and `LabExperimentRunner` which support traffic workloads).

Evidence:
- noir-lab/breakpoint_campaign.py:28-65,81
- docs/lab-breakpoint-campaigns.md:50

Execution flow:
Each trial invokes `_simulate_dependency` once per phase (`baseline`, `delay_only`, `combined`, `recovery`).

Runtime verification:
Confirmed by runtime output and static inspection.

Limitations:
Single-request mean cannot catch tail-latency (`p95`/`p99`) breaking points under load.

Missing components:
Use `noir-lab/workloads/generator.py` traffic windows + `MetricsAggregator` `p95` gating (`>= 10` requests).

Dependencies:
`workloads/generator.py`, `chaos_reporting.py`.

Recommended next action:
Support `--requests-per-phase` traffic windows and `p95 <= limit_ms` criterion.

### J36 — Multidimensional breakpoint exploration

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
Sweeps only 1 variable (`network_delay` `delay_ms`) while holding `workers` fixed at a caller-supplied scalar; no 2D/N-D Pareto frontier or multi-parameter breakpoint search exists.

Evidence:
- noir-lab/breakpoint_campaign.py:11-21,66-110

Execution flow:
Always fixes `workers` across the campaign.

Runtime verification:
Confirmed by static inspection.

Limitations:
Cannot automatically discover joint `(delay_ms, workers, loss_percent, memory_mb)` failure boundaries.

Missing components:
Multi-dimensional boundary search (e.g., adaptive Pareto frontier / Bayesian contour search).

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Add 2D `(delay_ms, workers)` frontier search.

### Category K — Combined fault intelligence

### K01 — Simultaneous injection of multiple faults

Implementation status: PARTIAL
Verification status: VERIFIED_RUNTIME
Maturity level: L2
Intelligence type: Numerical search and optimization

Description:
Simultaneous multi-fault injection exists ONLY in `noir-lab/breakpoint_campaign.py` (`apply_fault('network_delay')` + `simulated_workers=cpu` during the `combined` probe). Elsewhere (`shop_service.py`, `FaultInjection`, `CampaignSafetyEngine`), only 1 active fault per target is permitted.

Evidence:
- noir-lab/breakpoint_campaign.py:50-53
- noir-lab/applications/shop_service.py:66,123-130 (single `self.active_fault` dict)
- backend/apps/campaigns/safety.py:194-217 (blocks concurrent faults on same target)

Execution flow:
`breakpoint_campaign.py` sets `active_fault` to `network_delay` and calls `_simulate_dependency(..., simulated_workers=cpu)` simultaneously.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py`.

Limitations:
Cannot combine two `apply_fault()` faults simultaneously in `shop_service.py` (overwrites `self.active_fault`), nor inject simultaneous faults in real Docker containers via `noir fault` or `TestingCampaign`.

Missing components:
Multi-fault list in `LabApplicationState` and opt-in multi-fault orchestration in `cli/internal/faults/` & `CampaignSafetyEngine`.

Dependencies:
`breakpoint_campaign.py`, `shop_service.py`.

Recommended next action:
Allow `LabApplicationState.active_faults` list and controlled multi-fault leases in `TestingCampaign`.

### K02 — Network and CPU fault combination

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L2
Intelligence type: Numerical search and optimization

Description:
Implemented in `noir-lab/breakpoint_campaign.py` combining `network_delay` (`0..400` ms) with simulated CPU `workers` (`0..4`) on `LabApplicationState`.

Evidence:
- noir-lab/breakpoint_campaign.py:50-53
- noir-lab/applications/shop_service.py:151-160

Execution flow:
Produces additive modeled latency `2.0 + 25.0*workers + 0.25*delay_ms` (`59.5 ms` at 130 ms + 1 worker; `62.0 ms` at 140 ms + 1 worker).

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py`.

Limitations:
Simulated in-process math only; not real `tc netem` + `stress-ng`.

Missing components:
Real Docker `tc netem` + CPU stress combination.

Dependencies:
`breakpoint_campaign.py`, `shop_service.py`.

Recommended next action:
Add real container `network_delay` + `cpu_stress` combination support in `cli/internal/faults/`.

### K03 — Individual fault control experiments

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Runs fixed CPU control (`delay=0, workers=cpu`), per-step `delay_only` probes (`probe(app, 0)`), and a final failing-setting delay-only control (`measure(high['delay_ms'], 0)`).

Evidence:
- noir-lab/breakpoint_campaign.py:51,66,102

Execution flow:
Isolates individual effects of CPU (`27.0 ms`) and network delay (`37.0 ms` at 140 ms) under identical seeds and request order.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py`.

Limitations:
Specific to `breakpoint_campaign.py` only.

Missing components:
Generalize single-fault control runs to real-app combined experiments.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Reuse this control pattern whenever multi-fault real experiments are added.

### K04 — Combined fault control experiments

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Executes `combined = probe(app, cpu)` while `network_delay` is active at each step, and compares `delay=0, workers=cpu` (`control_failed` check) as the CPU-only control.

Evidence:
- noir-lab/breakpoint_campaign.py:52,66-70

Execution flow:
Combined probe determines step pass/fail verdict.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py`.

Limitations:
Specific to `breakpoint_campaign.py`.

Missing components:
None.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Maintain paired individual + combined control structure.

### K05 — Verification that individual faults pass independently

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Verifies `low['passed']` (`delay=0, workers=cpu`, `27.0 <= 60`) AND `control['passed']` (`delay=high, workers=0`, `37.0 <= 60`) before setting `requires_combination_in_trials = True`.

Evidence:
- noir-lab/breakpoint_campaign.py:66-70,101-109

Execution flow:
Both single-fault controls must pass across both repeat seeds.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py`.

Limitations:
None in `breakpoint_campaign.py`.

Missing components:
Extend independent-pass verification to real Docker faults.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Keep strict verification of both controls.

### K06 — Detection of failures caused by overlapping faults

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Identifies settings where overlapping `network_delay` + CPU `workers` breaches `limit_ms` (`62.0 ms > 60 ms`) even when each factor alone passes (`27.0 ms`, `37.0 ms`).

Evidence:
- noir-lab/breakpoint_campaign.py:50-53,101-110
- backend/apps/lab/tests.py:46-58

Execution flow:
Compares combined breach against both individual controls.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py`.

Limitations:
Only detects additive latency overlap in `LabApplicationState`, not non-linear resource deadlocks/cascades in real services.

Missing components:
Real multi-service overlapping fault detection.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Test overlapping fault behavior in multi-container Docker Compose targets.

### K07 — Combination attribution

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Computes boolean attribution `requires_combination_in_trials = bool(workers and control['passed'])` when `outcome == 'boundary_found'`.

Evidence:
- noir-lab/breakpoint_campaign.py:101-109

Execution flow:
Attributes whether overlapping CPU+network faults were necessary to reproduce the breach in the 2 trials.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` (`requires_combination_in_trials: true`).

Limitations:
Does not run when `no_failure_observed`, `control_failed`, `baseline_failed`, or `recovery_failed`.

Missing components:
Attribution for multi-fault error/status failures beyond latency threshold.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Expose attribution badge clearly in future frontend visualization.

### K08 — Evidence for `requires_combination_in_trials`

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Outputs complete trial-by-trial evidence in `steps[0]` (`delay=0, workers=1 -> 27.0 ms`), `steps[-2]` (`delay=140, workers=1 -> 62.0 ms`), and `steps[-1]` (`delay=140, workers=0 -> 37.0 ms`), persisted in `TestRun.logs`.

Evidence:
- noir-lab/breakpoint_campaign.py:66-110
- backend/apps/lab/views.py:58
- backend/apps/lab/tests.py:46-58

Execution flow:
Retains all step trial measurements supporting the attribution decision.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py`.

Limitations:
Evidence is modeled dependency latency only.

Missing components:
None within Noir Lab scope.

Dependencies:
`breakpoint_campaign.py`, `TestRun`.

Recommended next action:
Render the 3-way comparison (`CPU-only`, `Delay-only`, `Combined`) in UI.

### K09 — Controlled fault removal

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
`breakpoint_campaign.py` clears faults in `finally: app.clear_fault()` (`L53-55`), `LabExperimentRunner` clears in `finally`, `cli/internal/faults` runs executor `Rollback()`, and `CampaignOrchestrator` enforces `ActiveFaultLease` cleanup verification.

Evidence:
- noir-lab/breakpoint_campaign.py:53-55
- backend/apps/lab/runner.py:175-185
- backend/apps/campaigns/coordinator.py:1050-1118
- cli/internal/faults/executors/*.go

Execution flow:
All fault mechanisms implement guaranteed cleanup (`finally` / `defer` / lease verification).

Runtime verification:
Passed in `lab/tests.py`, `campaigns/tests.py`.

Limitations:
None in fault cleanup control flow.

Missing components:
None.

Dependencies:
`ActiveFaultLease`, `LabApplicationState`, `cli/internal/faults`.

Recommended next action:
Preserve `finally`/lease cleanup invariants.

### K10 — Recovery verification

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
`breakpoint_campaign.py` runs post-clear `recovery` probe (`L56-57`), `cli/internal/faults/experiment.go` measures recovery probes & RTO, and `CampaignOrchestrator.verify_fault_cleanup` gates resumption on `CLEANED` leases.

Evidence:
- noir-lab/breakpoint_campaign.py:56-57
- cli/internal/faults/experiment.go:250-340
- backend/apps/campaigns/coordinator.py:1050-1118

Execution flow:
Halts campaign if post-clear recovery check fails.

Runtime verification:
Passed in `lab/tests.py`, `campaigns/tests.py`, `test_measurement_invariants.py`.

Limitations:
`breakpoint_campaign.py` uses a single recovery probe vs multi-probe streak in `experiment.go`.

Missing components:
Consecutive healthy streak recovery checks in `breakpoint_campaign.py`.

Dependencies:
`breakpoint_campaign.py`, `experiment.go`, `CampaignOrchestrator`.

Recommended next action:
Keep recovery verification mandatory across all engines.

### K11 — Sequential fault combinations

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No workflow orchestrates sequential multi-fault chains (e.g., fault A followed immediately by fault B to test compounding recovery debt); `LabApplicationState` resets/creates fresh fixtures per trial and `TestingCampaign` blocks overlapping leases.

Evidence:
- noir-lab/breakpoint_campaign.py:42-58
- noir-lab/scenarios/library.py:1-107 (single fault per scenario)
- backend/apps/campaigns/safety.py:194-217

Execution flow:
Inspected `scenarios/library.py`, `breakpoint_campaign.py`, and `campaigns/coordinator.py`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Cannot test cascading/compounding sequential faults.

Missing components:
Sequential fault-chain scenario runner.

Dependencies:
`scenarios/library.py`, `CampaignOrchestrator`.

Recommended next action:
Add sequential multi-fault scenario chaining in Noir Lab and `TestingCampaign`.

### K12 — Exploration of more than two fault dimensions

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
Maximum simultaneous combination anywhere in the codebase is 2 (`network_delay` + simulated `workers` in `breakpoint_campaign.py`); 3+ fault dimensions are unsupported.

Evidence:
- noir-lab/breakpoint_campaign.py:11-55
- noir-lab/applications/shop_service.py:66 (`self.active_fault` is singular)

Execution flow:
Inspected `breakpoint_campaign.py` and `shop_service.py`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Cannot explore 3+ simultaneous impairments (e.g., network delay + packet loss + memory leak + CPU).

Missing components:
Multi-fault registry in `LabApplicationState` and N-D search planner.

Dependencies:
`shop_service.py`, `breakpoint_campaign.py`.

Recommended next action:
Refactor `LabApplicationState.active_fault` into a list/dict keyed by fault type.

### K13 — Automatic identification of relevant fault combinations

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
The user explicitly supplies `workers` and `max_delay_ms` to `breakpoint_campaign.py`; Noir never automatically discovers or proposes which fault pairs/triples to combine (aside from static prose text in `chaos_reporting.py:886,890`).

Evidence:
- backend/apps/projects/chaos_reporting.py:886,890 (static text strings only)
- backend/apps/intelligence/templates.py:298-368 (single fault recommendations only)

Execution flow:
Inspected `templates.py` and `chaos_reporting.py`.

Runtime verification:
Confirmed by static inspection.

Limitations:
No automated combination discovery based on architecture/dependencies.

Missing components:
Dependency-graph / telemetry-driven fault-combination recommender.

Dependencies:
`ExperimentRecommendationsView`, `Lynx`.

Recommended next action:
Generate paired fault recommendations from discovered container topologies.

### K14 — Fault interaction analysis

Implementation status: PARTIAL
Verification status: VERIFIED_RUNTIME
Maturity level: L2
Intelligence type: Numerical search and optimization

Description:
Restricted to checking `requires_combination_in_trials` in `breakpoint_campaign.py`; no synergy/interaction coefficient, super-linear amplification detection, or general ANOVA/interaction model exists.

Evidence:
- noir-lab/breakpoint_campaign.py:101-110

Execution flow:
Tests whether `network_delay` alone fails vs requires `workers`.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py`.

Limitations:
Because `shop_service.py` uses a purely linear additive formula (`2 + 25*w + 0.25*d`), non-linear fault amplification is neither modeled nor analyzed.

Missing components:
Super-additive interaction term detection.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Compute interaction excess `combined - (cpu_delta + net_delta + base)` in reports.

### K15 — Reproducibility of combined fault failures

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`breakpoint_campaign.py` uses deterministic seeds `(seed, seed + 1)` on fresh isolated `LabApplicationState` instances and requires both repeats to agree (`verdicts[0] == verdicts[1]`).

Evidence:
- noir-lab/breakpoint_campaign.py:35-63
- noir-lab/applications/shop_service.py:51-75

Execution flow:
Running with the same `(variant, limit_ms, workers, max_delay_ms, seed)` reproduces identical output.

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py`.

Limitations:
Limited to deterministic in-process fixture.

Missing components:
Seeded workload reproducibility for real Docker apps.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Maintain deterministic seed tracking.

### K16 — Regression generation from combined fault failures

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`LabBreakpointView` saves only a `TestRun`, whereas `TestDraftView` requires a `FaultInjection` or `TestRequirement` and `FAULT_TEMPLATES` only accepts single `fault_type` keys.

Evidence:
- backend/apps/lab/views.py:50-63
- backend/apps/projects/regression_drafts.py:80-125
- backend/apps/intelligence/templates.py:19-56

Execution flow:
Inspected `TestDraftView` and `LabBreakpointView`; no bridge exists from breakpoint findings to regression drafts.

Runtime verification:
Confirmed by static inspection.

Limitations:
Combined fault breakpoints cannot automatically generate regression test drafts.

Missing components:
Multi-fault / breakpoint draft template in `templates.py` and `TestDraftView` support for Lab breakpoint `TestRun`s.

Dependencies:
`TestDraftView`, `LabBreakpointView`, `templates.py`.

Recommended next action:
Add a `breakpoint_threshold` draft template generating pytest latency assertion drafts.

### K17 — Combined fault exploration against real applications

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No mechanism runs simultaneous combined faults or breakpoint exploration against real Dockerized or deployed applications (`CampaignSafetyEngine` enforces 1 fault per target, `noir fault inject` accepts 1 fault type, and `breakpoint_campaign.py` only runs `LabApplicationState`).

Evidence:
- backend/apps/campaigns/safety.py:194-217
- cli/cmd/fault.go:103-126
- noir-lab/breakpoint_campaign.py:28-55

Execution flow:
Inspected CLI fault commands, campaign safety engine, and breakpoint runner.

Runtime verification:
Confirmed by static inspection.

Limitations:
Real-app combined chaos testing is blocked by both CLI design and safety checks.

Missing components:
Controlled multi-fault lease support in `cli/internal/faults/` and `CampaignSafetyEngine`.

Dependencies:
`cli/internal/faults/`, `CampaignSafetyEngine`.

Recommended next action:
Implement paired `network_delay` + `cpu_stress` execution in `cli/internal/faults/`.

### Category L — Autonomous reliability campaigns

### L01 — Autonomous campaign creation

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`POST /api/project/<id>/campaigns/` and `noir campaign create` create structured `TestingCampaign`s from pre-approved `ApprovedRegressionTest` IDs (`CampaignWorkspace.tsx` also has a creation form), **but** campaigns do not auto-select tests or fault scenarios autonomously, and `CampaignCreateSerializer` omits `execution_mode`/`adaptive_policy`/`pinned_model`.

Evidence:
- backend/apps/campaigns/views.py:36-83
- backend/apps/campaigns/serializers.py:27-53
- cli/cmd/campaign.go:318-375
- frontend/src/components/CampaignWorkspace.tsx:250-350

Execution flow:
User explicitly supplies `items` (`approval_id` list) and budget/strategy settings.

Runtime verification:
Passed in `campaigns/tests.py` and `campaign_test.go`.

Limitations:
Not autonomous (user picks tests manually), and `CampaignCreateSerializer` drops `execution_mode` from CLI.

Missing components:
Fix `CampaignCreateSerializer` (`execution_mode`, `adaptive_policy_id`, `pinned_model_id`) and optional auto-selection from `PullRequestTestSelection` / `ExperimentRecommendations`.

Dependencies:
`TestingCampaign`, `ApprovedRegressionTest`.

Recommended next action:
Add `execution_mode` and `adaptive_policy_id` to `CampaignCreateSerializer`.

### L02 — Campaign execution engine

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Autonomous orchestration

Description:
`CampaignOrchestrator` (`campaigns/coordinator.py`, 1118 lines) implements a full lease-based state machine (`DRAFT -> QUEUED -> RUNNING -> PAUSING/PAUSED/CANCELLING/CLEANING_UP -> COMPLETED/FAILED/CANCELLED/TIMED_OUT/SAFETY_ABORTED`) with Go CLI runner polling.

Evidence:
- backend/apps/campaigns/coordinator.py:53-1118 (`CampaignOrchestrator`)
- backend/apps/campaigns/lifecycle.py:15-135
- cli/cmd/campaign.go:104-304 (`noir campaign run`)
- backend/apps/campaigns/tests.py (11 test methods)

Execution flow:
`noir campaign run` registers runner heartbeat, starts campaign, polls `/dispatch/`, acknowledges leases, executes SHA-256-verified pytest files, ingests telemetry, and submits results/cleanup.

Runtime verification:
Passed in `campaigns/tests.py` (`manage.py test apps`) and `campaign_test.go` (`make -C cli test`).

Limitations:
Executes approved regression pytest tests only; does not orchestrate live `FaultInjection` commands on target containers automatically (only tracks `ActiveFaultLease` cleanup verification).

Missing components:
Automated fault injection executor dispatch inside `noir campaign run`.

Dependencies:
`CampaignOrchestrator`, `cli/cmd/campaign.go`.

Recommended next action:
Wire `cli/internal/faults` execution into `noir campaign run` when `fault_config` is specified.

### L03 — Sequential experiment execution

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Autonomous orchestration

Description:
`SequentialStrategy` and `FixedBudgetStrategy` dispatch campaign items sequentially with `select_for_update()` concurrency control.

Evidence:
- backend/apps/campaigns/strategies.py:9-95
- backend/apps/campaigns/tests.py

Execution flow:
Selects next pending item in `order_index` order.

Runtime verification:
Passed in `campaigns/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`CampaignOrchestrator`, `SequentialStrategy`.

Recommended next action:
Keep sequential strategy as default.

### L04 — Adaptive selection of subsequent experiments

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Hybrid (ML + rule-based)

Description:
`AdaptiveDecisionArbiter` decides whether to repeat (`CONTINUE`) or skip remaining attempts (`STOP_SUFFICIENT_EVIDENCE`) on the *current* test item, and `StopOnFailureStrategy` halts on failure — **but** campaigns do not dynamically pick or synthesize *new* subsequent fault experiments.

Evidence:
- backend/apps/campaigns/coordinator.py:883-923
- backend/apps/campaigns/strategies.py:125-164

Execution flow:
Adapts repetition count per fixed `CampaignTestItem`; cannot insert new tests/faults.

Runtime verification:
Passed in `campaigns/tests.py` and `ml_models/tests.py`.

Limitations:
Test list is frozen in `pinned_snapshot` at `start_campaign`.

Missing components:
Dynamic next-experiment selection (`NEXT_TEST`, `RUN_DIAGNOSTIC_TEST`).

Dependencies:
`CampaignOrchestrator`, `strategies.py`.

Recommended next action:
Integrate `Noir-Plan` / `ExperimentRecommendations` into dynamic campaign expansion.

### L05 — Autonomous failure investigation

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
When a campaign attempt fails, `AdaptiveDecisionArbiter` / `StopOnFailureStrategy` halts the item/campaign and generates `CampaignReport`; no automated failure investigation or diagnostic follow-up run is triggered.

Evidence:
- backend/apps/campaigns/coordinator.py:883-935
- backend/apps/campaigns/strategies.py:125-145

Execution flow:
Inspected `coordinator.py`; failure stops the item/campaign without spawning diagnostic probes.

Runtime verification:
Confirmed by static inspection.

Limitations:
Engineers must manually inspect failures and trigger chaos/regression follow-ups.

Missing components:
Autonomous diagnostic follow-up workflow on test failure.

Dependencies:
`CampaignOrchestrator`, `Noir-Diagnose`.

Recommended next action:
Add optional post-failure diagnostic step before campaign completion.

### L06 — Autonomous anomaly investigation

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Hybrid (ML + deterministic)

Description:
`coordinator.py:871-909` detects anomalies via `AnomalyDetector.assess()` and prevents `ML_ADAPTIVE` early stopping (`anomaly_severity >= 0.75`), **but** does not launch diagnostic follow-up experiments or isolate the anomaly cause.

Evidence:
- backend/apps/campaigns/coordinator.py:871-909
- backend/apps/ml_models/adaptive_engine.py:130,150-152

Execution flow:
Persists `AnomalyEvent` and forces remaining fixed budget attempts to continue.

Runtime verification:
Passed in `campaigns/tests.py` and `ml_models/tests.py`.

Limitations:
Does not investigate why the anomaly occurred.

Missing components:
Anomaly-triggered diagnostic run or automatic draft creation.

Dependencies:
`AnomalyDetector`, `CampaignOrchestrator`.

Recommended next action:
Trigger automatic diagnostic capture when `AnomalyEvent` severity is `critical`.

### L07 — Campaign hypothesis generation

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`TestingCampaign` takes a free-text `objective` string and pre-approved test IDs; it does not formulate testable reliability hypotheses (unlike single `FaultInjection` reports which evaluate predefined chaos hypotheses).

Evidence:
- backend/apps/campaigns/models.py:30-80
- backend/apps/campaigns/reporting.py:12-177

Execution flow:
Inspected `campaigns/models.py` and `reporting.py`.

Runtime verification:
Confirmed by static inspection.

Limitations:
No structured hypothesis objects on `TestingCampaign`.

Missing components:
Structured campaign hypothesis generator tied to fault configs and SLOs.

Dependencies:
`TestingCampaign`, `HypothesisEvaluator`.

Recommended next action:
Attach formal hypothesis contracts to `TestingCampaign` and `CampaignTestItem`.

### L08 — Automated hypothesis verification

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Single `FaultInjection` reports verify hypotheses via `HypothesisEvaluator` (`chaos_reporting.py:191-327`), and `TestingCampaign` verifies pinned pytest assertions (`passed`/`failed`), **but** campaigns lack formal hypothesis-level verdict scoring.

Evidence:
- backend/apps/projects/chaos_reporting.py:191-327 (`HypothesisEvaluator`)
- backend/apps/campaigns/coordinator.py:720-755

Execution flow:
`HypothesisEvaluator` scores `VALIDATED`/`VIOLATED`/`INCONCLUSIVE` for `FaultInjection`; `TestingCampaign` aggregates pytest pass/fail counts.

Runtime verification:
Passed in `test_report_engine.py` and `campaigns/tests.py`.

Limitations:
No unified hypothesis verdict across autonomous campaigns.

Missing components:
Campaign-level hypothesis verification engine.

Dependencies:
`HypothesisEvaluator`, `CampaignReport`.

Recommended next action:
Bridge `HypothesisEvaluator` into `CampaignReport`.

### L09 — Intelligent campaign termination

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (ML + statistical + rule-based)

Description:
Terminates campaigns cleanly upon item completion, `StopOnFailureStrategy` failure, `STOP_SUFFICIENT_EVIDENCE` (statistical/ML), budget exhaustion, wall-clock `deadline_at` (`TIMED_OUT`), user cancel, or `emergency_stop` (`SAFETY_ABORTED`).

Evidence:
- backend/apps/campaigns/coordinator.py:926-970
- backend/apps/campaigns/strategies.py:125-145
- backend/apps/campaigns/budget.py:140-176

Execution flow:
Evaluates strategy completion, cleanup leases, and deadline after every attempt.

Runtime verification:
Passed in `campaigns/tests.py`.

Limitations:
Intelligent early-stop termination only activates if `adaptive_policy` was attached via DB/ORM (blocked from API creation by `CampaignCreateSerializer`).

Missing components:
Fix `CampaignCreateSerializer`.

Dependencies:
`CampaignOrchestrator`, `AdaptiveDecisionArbiter`.

Recommended next action:
Enable `adaptive_policy` selection on campaign creation.

### L10 — Fault intensity adjustment during campaigns

Implementation status: PARTIAL
Verification status: VERIFIED_RUNTIME
Maturity level: L2
Intelligence type: Numerical search and optimization

Description:
Implemented ONLY inside `noir-lab/breakpoint_campaign.py` (varying `delay_ms`); `TestingCampaign` (`apps/campaigns`) keeps `approved_fault_config` / `item.fault_config` static throughout a campaign.

Evidence:
- noir-lab/breakpoint_campaign.py:79-100
- backend/apps/campaigns/models.py:60-65 (`approved_fault_config` static)

Execution flow:
Breakpoint campaign adapts `delay_ms`; `TestingCampaign` pins static configs.

Runtime verification:
Breakpoint adaptation verified in `lab/tests.py` and standalone run.

Limitations:
No dynamic fault-intensity escalation/de-escalation in `TestingCampaign`.

Missing components:
Integrate `breakpoint_campaign` numerical exploration into `TestingCampaign`.

Dependencies:
`breakpoint_campaign.py`, `CampaignOrchestrator`.

Recommended next action:
Add adaptive intensity step support inside `CampaignTestItem`.

### L11 — Campaign execution budgets

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`ExecutionBudgetManager` atomically enforces `max_total_attempts` (`1..100`), `max_attempts_per_test` (`1..20`), `max_duration_seconds` (`10..7200`), `execution_timeout_seconds` (`5..900`), `max_concurrency` (`1..8`), and `max_infra_retries` (`0..10`).

Evidence:
- backend/apps/campaigns/budget.py:28-176
- backend/apps/campaigns/serializers.py:41-46

Execution flow:
All reservations run inside `transaction.atomic()` with `select_for_update()`.

Runtime verification:
Passed in `campaigns/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`ExecutionBudgetManager`.

Recommended next action:
Maintain strict atomic budget enforcement.

### L12 — Campaign safety limits

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
`CampaignSafetyEngine` enforces allowed environments, `production_authorized` double-gate, max 3 active campaigns/project, registered target checks, fault parameter bounds, and blast-radius concurrency limits.

Evidence:
- backend/apps/campaigns/safety.py:25-219
- backend/apps/campaigns/tests.py (`test_safety_policy_blocks_unregistered_and_out_of_bounds_faults`)

Execution flow:
Runs before validation, start, and every attempt dispatch.

Runtime verification:
Passed in `campaigns/tests.py`.

Limitations:
None in `CampaignSafetyEngine` itself.

Missing components:
None.

Dependencies:
`CampaignSafetyEngine`.

Recommended next action:
Keep decoupled from ML so safety never degrades.

### L13 — Campaign cancellation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Supports graceful `cancel` (`CANCELLING -> CANCELLED`) and immediate `emergency-stop` (`CLEANING_UP -> SAFETY_ABORTED`), plus CLI `SIGINT`/`SIGTERM` forwarding to `/cancel/`.

Evidence:
- backend/apps/campaigns/coordinator.py:320-397
- backend/apps/campaigns/views.py:165-195
- cli/cmd/campaign.go:130-145

Execution flow:
Marks active fault leases `CLEANUP_REQUESTED`, stops new dispatches, and waits for cleanup verification before terminal transition.

Runtime verification:
Passed in `campaigns/tests.py` and `campaign_test.go`.

Limitations:
None.

Missing components:
None.

Dependencies:
`CampaignOrchestrator`, `ActiveFaultLease`.

Recommended next action:
Ensure `CampaignWorkspace.tsx` renders cleanup verification instructions clearly.

### L14 — Campaign pause and resume

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Supports `pause_campaign` (`RUNNING -> PAUSING -> PAUSED`, releasing active faults) and `resume_campaign` (`PAUSED -> RUNNING`, re-validating safety & deadline and blocking if `cleanup_status == INTERVENTION_REQUIRED`).

Evidence:
- backend/apps/campaigns/coordinator.py:259-318
- backend/apps/campaigns/views.py:143-164
- cli/cmd/campaign.go:395-430
- frontend/src/components/CampaignWorkspace.tsx:305-330

Execution flow:
Wait-for-inflight pause ensures fault cleanup before `PAUSED`; resume re-checks safety.

Runtime verification:
Passed in `campaigns/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`CampaignOrchestrator`.

Recommended next action:
Keep cleanup-before-resume invariant.

### L15 — Campaign checkpointing

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Persists full campaign progress transactionally in `TestingCampaign`, `CampaignTestItem`, `ExecutionAttempt`, `ActiveFaultLease`, and `pinned_snapshot`, and reconciles stale/expired leases (`reclaim_expired_leases`), **but** there is no explicit named checkpoint snapshot/restore API for arbitrary rollback-to-checkpoint.

Evidence:
- backend/apps/campaigns/coordinator.py:88-179 (`reclaim_expired_leases`)
- backend/apps/campaigns/models.py:57,106-190

Execution flow:
Database state acts as durable checkpoint across pause/resume and runner crashes/lease timeouts.

Runtime verification:
Passed in `campaigns/tests.py` (`test_lease_expiration_and_fencing_blocks_stale_runner`).

Limitations:
No explicit checkpoint export or replay-from-step-K mechanism.

Missing components:
Optional step-level checkpoint resume for long multi-stage campaigns.

Dependencies:
`TestingCampaign`, `ExecutionAttempt`.

Recommended next action:
Ensure runner crash recovery tests run against Postgres in staging.

### L16 — Campaign history

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Maintains full history of `TestingCampaign`s, `ExecutionAttempt`s, `CampaignEvent`s, and `CampaignReport`s via paginated APIs, CLI, and `CampaignWorkspace.tsx`.

Evidence:
- backend/apps/campaigns/models.py:30-338
- backend/apps/campaigns/views.py:36-47,200-240
- frontend/src/components/CampaignWorkspace.tsx:430-662

Execution flow:
Queryable per project with event timeline and attempt drill-down.

Runtime verification:
Passed in `campaigns/tests.py` (`dev.sqlite3` holds 1 campaign, 4 attempts, 14 events).

Limitations:
None.

Missing components:
None.

Dependencies:
Django ORM.

Recommended next action:
Add campaign filtering by environment/status in UI.

### L17 — Campaign result persistence

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Persists immutable `CampaignReport` JSON, `ExecutionAttempt` rows, `TestRun` / `TestCaseResult` / `RegressionExecution` records, and `ExecutionDecision` / `AdaptiveDecisionRecord` records.

Evidence:
- backend/apps/campaigns/reporting.py:12-177
- backend/apps/campaigns/coordinator.py:670-925

Execution flow:
Generated automatically upon terminal campaign transition.

Runtime verification:
Passed in `campaigns/tests.py` (`dev.sqlite3` has `CampaignReport #1`).

Limitations:
`CampaignReport.report_data` hardcodes `engine_mode='deterministic_local_policy'` and `ml_model_available=False` even when ML adaptive policy ran.

Missing components:
Reflect actual `AdaptiveDecisionRecord` `engine_mode`/`ml_model_available` in `campaigns/reporting.py:122-123`.

Dependencies:
`CampaignReport`.

Recommended next action:
Fix hardcoded `engine_mode` / `ml_model_available` in `campaigns/reporting.py`.

### L18 — Autonomous generation of regression drafts

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
Neither `TestingCampaign` completion nor failed `FaultInjection` completion automatically triggers `TestDraftView` / `generate_fault_criterion_draft`; draft generation always requires explicit user action (`POST .../test-drafts/`).

Evidence:
- backend/apps/campaigns/coordinator.py
- backend/apps/projects/regression_drafts.py:89-165

Execution flow:
Inspected `coordinator.py` and `regression_drafts.py`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Failed experiments or campaign anomalies do not automatically produce draft regressions for human review.

Missing components:
Post-failure hook generating `RegressionTestDraft` candidates pending human approval.

Dependencies:
`CampaignOrchestrator`, `TestDraftView`.

Recommended next action:
Optionally create pending `RegressionTestDraft` proposals on failed `FaultInjection` completion.

### L19 — Human approval checkpoints

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Human approval is required before `ApprovedRegressionTest` creation (`RegressionPilotView` `intent='approve'`), before model rollout (`APPROVED` state), and for production campaigns (`production_authorized`), **but** there is no mid-campaign human approval pause gate before escalating fault intensity or executing risky steps.

Evidence:
- backend/apps/projects/regression_execution.py:99-124
- backend/apps/ml_models/registry.py:37-77
- backend/apps/campaigns/safety.py:47-63

Execution flow:
Approval gates exist pre-campaign and pre-model-deployment.

Runtime verification:
Passed in `test_regression_execution.py`, `ml_models/tests.py`, `campaigns/tests.py`.

Limitations:
No mid-campaign interactive approval checkpoint (`WAITING_FOR_APPROVAL` state).

Missing components:
Mid-campaign approval gate for high-blast-radius fault escalation.

Dependencies:
`CampaignOrchestrator`.

Recommended next action:
Add optional approval checkpoint status when expanding to multi-fault real campaigns.

### L20 — Autonomous reliability summaries

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Automatically compiles `CampaignReport` upon terminal state (`summary`, `budget_utilization`, `cleanup_status`, `safety_events`, `tests`, `execution_records`, `remaining_uncertainties`) and `CollectiveReportAggregator` across faults.

Evidence:
- backend/apps/campaigns/reporting.py:12-177
- backend/apps/projects/chaos_reporting.py:898-1163

Execution flow:
Generated synchronously on campaign completion or collective report request.

Runtime verification:
Passed in `campaigns/tests.py` and `test_report_engine.py`.

Limitations:
Deterministic summary templates only.

Missing components:
Include anomaly summaries and ML decision probabilities in `CampaignReport`.

Dependencies:
`CampaignReport`, `CollectiveReportAggregator`.

Recommended next action:
Embed `AnomalyEvent` count and `AdaptiveDecisionRecord` summary in `CampaignReport`.

### L21 — Campaign integration with Noir-Predict

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`CampaignOrchestrator.submit_attempt_result` invokes `AdaptiveDecisionArbiter` -> `NoirPredictPredictor` (`campaigns/coordinator.py:883-923`) when `campaign.adaptive_policy` or `pinned_model` is attached, **but** `CampaignCreateSerializer` omits `adaptive_policy`, `pinned_model`, and `execution_mode`, blocking API/CLI users from enabling it.

Evidence:
- backend/apps/campaigns/coordinator.py:883-923
- backend/apps/campaigns/serializers.py:27-53

Execution flow:
Works when `adaptive_policy_id` / `pinned_model_id` is set in DB (confirmed by `TestingCampaign #1` in `dev.sqlite3`); unreachable via `POST /campaigns/`.

Runtime verification:
Backend arbitration tested in `ml_models/tests.py`; `dev.sqlite3` `TestingCampaign #1` has `pinned_model_id=6`.

Limitations:
Missing serializer fields + `coordinator.py` drops `attempt_number` / `timeout_count` / `throughput_rps` from `feat_dict` + `CampaignReport` still logs `ml_model_available=False`.

Missing components:
Expose fields in `CampaignCreateSerializer`, hydrate complete `feat_dict`, and update `campaigns/reporting.py`.

Dependencies:
`CampaignOrchestrator`, `NoirPredictPredictor`.

Recommended next action:
Fix `CampaignCreateSerializer` and `coordinator.py` telemetry feature hydration.

### L22 — Campaign integration with Noir-Detect

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`CampaignOrchestrator.submit_attempt_result` automatically calls `AnomalyDetector.assess(..., persist_event=True)` on every completed campaign attempt and forwards `severity_score` to veto `ML_ADAPTIVE` early stopping.

Evidence:
- backend/apps/campaigns/coordinator.py:870-881,909
- backend/apps/ml_models/detect_pipeline.py:252-437

Execution flow:
Runs non-fatally after telemetry ingestion on every attempt result.

Runtime verification:
Passed in `campaigns/tests.py` and `ml_models/tests.py`.

Limitations:
`feat_dict` omits `current_timeout_count`, `recovery_duration_s`, and `current_throughput_rps` during campaign attempt evaluation; contextual baselines are `lab::*` unless real baselines exist.

Missing components:
Populate all 6 `ANOMALY_FEATURE_KEYS` from `ExecutionTelemetrySummary` in `coordinator.py`.

Dependencies:
`CampaignOrchestrator`, `AnomalyDetector`.

Recommended next action:
Read `ExecutionTelemetrySummary` directly into `feat_dict` in `coordinator.py`.

### L23 — Campaign integration with Noir-Diagnose

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No `Noir-Diagnose` model exists and `apps/campaigns/` never calls `RootCauseIndicator` or any diagnostic module.

Evidence:
- backend/apps/campaigns/coordinator.py
- backend/apps/intelligence/contracts.py:17

Execution flow:
Inspected all files in `apps/campaigns/`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Campaign failures have no automated root-cause diagnosis.

Missing components:
`Noir-Diagnose` integration in `CampaignOrchestrator` / `CampaignReport`.

Dependencies:
`apps.campaigns`, `Noir-Diagnose`.

Recommended next action:
Integrate failure diagnosis into campaign failure handling.

### L24 — Campaign integration with Noir-Plan

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`apps/campaigns/` does not integrate with `ExperimentRecommendationsView` or any `Noir-Plan` planner (`strategies.py` only iterates static user-supplied `CampaignTestItem`s).

Evidence:
- backend/apps/campaigns/strategies.py:1-164
- backend/apps/projects/experiment_recommendations.py

Execution flow:
Inspected `campaigns/strategies.py` and `coordinator.py`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Campaigns cannot plan what to test next outside their static item list.

Missing components:
Planner-assisted campaign item selection and dynamic test scheduling.

Dependencies:
`apps.campaigns`, `Noir-Plan`.

Recommended next action:
Add a `Noir-Plan` strategy or campaign generator endpoint.

### L25 — Campaign integration with breakpoint exploration

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`noir-lab/breakpoint_campaign.py` and `LabBreakpointView` are completely separate from `apps/campaigns/` (`TestingCampaign` / `CampaignOrchestrator`), writing only to `TestRun`.

Evidence:
- noir-lab/breakpoint_campaign.py
- backend/apps/lab/views.py:31-63
- backend/apps/campaigns/coordinator.py

Execution flow:
Inspected `lab/views.py` and `campaigns/`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Breakpoint discovery cannot be scheduled or managed as a `TestingCampaign`.

Missing components:
Campaign strategy or item type for breakpoint exploration.

Dependencies:
`apps.campaigns`, `breakpoint_campaign.py`.

Recommended next action:
Consider wrapping breakpoint runs as a `TestingCampaign` strategy for real apps.

### L26 — End-to-end Inject -> Observe -> Analyze -> Generate -> Verify -> Repeat workflow

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Autonomous orchestration

Description:
Each individual stage exists in Noir, **but the loop is NOT closed autonomously end-to-end**: `FaultInjection` (Inject -> Observe -> Analyze) stops at manual report; user must manually click Draft -> Map -> Approve (Generate); and `TestingCampaign` / `noir regression` (Verify -> Repeat) runs pre-approved pytest files without triggering new fault injections or auto-drafting new regressions on failures.

Evidence:
- backend/apps/projects/views.py (`FaultInjection`)
- backend/apps/projects/chaos_reporting.py (`Analyze`)
- backend/apps/projects/regression_drafts.py (`Generate`)
- backend/apps/projects/regression_execution.py (`Approve`)
- backend/apps/campaigns/coordinator.py (`Verify -> Repeat`)
- cli/cmd/fault.go, cli/cmd/regression.go, cli/cmd/campaign.go

Execution flow:
Human-in-the-loop manual transitions separate Inject/Analyze from Generate, and Generate from Verify/Repeat.

Runtime verification:
Individual stages verified across `manage.py test apps` (164 tests) and `make -C cli test` (25 tests).

Limitations:
No single automated orchestrator connects Fault Injection -> Analysis -> Draft Generation -> Verification -> Adaptive Repeat end-to-end.

Missing components:
Orchestrator linking `FaultInjection` -> auto-draft proposal -> human approval gate -> `TestingCampaign` fault+regression execution.

Dependencies:
All Noir subsystems.

Recommended next action:
Build an optional guided workflow orchestrator preserving human approval before code execution.

### Category M — Noir Lab and training environment

### M01 — Dedicated Noir Lab environment

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Isolated `noir-lab/` package (`applications/shop_service.py`, `scenarios/library.py`, `workloads/generator.py`, `breakpoint_campaign.py`, `docker-compose.yml`) and `backend/apps/lab/` (`runner.py`, `dataset_builder.py`, `models.py`, `views.py`).

Evidence:
- noir-lab/
- backend/apps/lab/
- noir-lab/docker-compose.yml:1-31

Execution flow:
Runs local ephemeral HTTP fixtures bound strictly to `127.0.0.1` (or isolated `noir-lab-net` Docker network) and rejects `'prod'` environments.

Runtime verification:
Passed in `lab/tests.py` (`manage.py test apps`).

Limitations:
None in isolation boundary.

Missing components:
None.

Dependencies:
Python stdlib, SQLite in-memory, `ThreadingHTTPServer`.

Recommended next action:
Keep strict `127.0.0.1` and non-production environment guards.

### M02 — Simulated application fixtures

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`LabApplicationState` (`noir-lab/applications/shop_service.py`) simulates an e-commerce/shop app with in-memory SQLite products, dict cache, background worker queue, memory tracking, and HTTP endpoints (`/health`, `/products`, `/cache/featured`, `/external`, `/jobs`).

Evidence:
- noir-lab/applications/shop_service.py:51-280 (`LabApplicationState`, `create_lab_server`)

Execution flow:
Supports both HTTP server execution (`LabExperimentRunner`) and direct in-process dependency probing (`breakpoint_campaign.py`).

Runtime verification:
Passed in `lab/tests.py` and `python3 noir-lab/breakpoint_campaign.py`.

Limitations:
Single synthetic domain (`shop_service`) only.

Missing components:
Additional simulated service architectures (auth service, queue-backed microservice).

Dependencies:
Python `sqlite3`, `http.server`, `queue`, `tracemalloc`.

Recommended next action:
Add a second multi-service fixture to test cross-service fault propagation.

### M03 — Shop service simulation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`noir-lab/applications/shop_service.py` implements `LabApplicationState` + `ShopRequestHandler` serving products, featured cache, external calls, background jobs, and fault control endpoints.

Evidence:
- noir-lab/applications/shop_service.py:1-320

Execution flow:
Started on `127.0.0.1:0` per run by `LabExperimentRunner` or via `docker-compose.yml` (`8091`/`8092`).

Runtime verification:
Passed in `lab/tests.py` and `ml_models/tests.py`.

Limitations:
Latency/failures are deterministic/seeded Python simulations.

Missing components:
None.

Dependencies:
`shop_service.py`.

Recommended next action:
Keep clearly labeled as synthetic Lab fixture.

### M04 — Healthy application variants

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Defines `healthy_v1` (`is_defective=False`, `known_defect_category='none'`) featuring graceful cache fallback, retry-with-backoff, recovery cleanup, and bounded memory.

Evidence:
- noir-lab/applications/shop_service.py:17-22 (`healthy_v1`)

Execution flow:
Used as negative/normal baseline control across Lab matrices and breakpoint campaigns.

Runtime verification:
Passed in `lab/tests.py` and `breakpoint_campaign.py`.

Limitations:
Only 1 healthy variant exists vs 5 defective variants.

Missing components:
Additional healthy variants (e.g., circuit-breaker healthy variant, high-concurrency healthy variant).

Dependencies:
`VARIANT_DEFINITIONS`.

Recommended next action:
Add diverse healthy architectural variants to avoid overfitting to `healthy_v1`.

### M05 — Intentionally faulty application variants

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Defines 5 intentionally defective variants: `defective_no_fallback`, `defective_memory_leak`, `defective_excessive_retries`, `defective_incomplete_recovery`, and `defective_intermittent_timeout`.

Evidence:
- noir-lab/applications/shop_service.py:23-48 (`VARIANT_DEFINITIONS`)

Execution flow:
Each variant encodes an intentional reliability defect while keeping ground-truth defect metadata isolated from predictive features.

Runtime verification:
Passed in `lab/tests.py` (`6` total variants confirmed).

Limitations:
All 5 variants are variations of the same single-process Python `shop_service`.

Missing components:
Multi-service / database-lock / async-race defective variants.

Dependencies:
`VARIANT_DEFINITIONS`.

Recommended next action:
Expand defective variant patterns as new fault classes are added.

### M06 — Database dependency simulation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`LabApplicationState` maintains an in-memory SQLite DB (`sqlite3.connect(':memory:')`) and simulates DB disconnection (`database_unavailability`) and DB latency (`_simulate_dependency('db', ...)`).

Evidence:
- noir-lab/applications/shop_service.py:55-65,138-210

Execution flow:
Simulates DB latency and 503 unavailability under `db_connection_interruption` and `breakpoint_campaign.py`.

Runtime verification:
Passed in `lab/tests.py` and `breakpoint_campaign.py`.

Limitations:
In-memory SQLite simulation (`time.sleep`) rather than real Postgres/MySQL network socket failures.

Missing components:
Optional Postgres testcontainer Lab target.

Dependencies:
`sqlite3`, `shop_service.py`.

Recommended next action:
Keep in-memory fixture fast for unit tests; add optional Postgres container scenario in `docker-compose.yml`.

### M07 — Network fault simulation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Simulates `network_delay` (`latency_ms`) and `network_loss` (`loss_percent`) in `shop_service.py` via `time.sleep` and seeded RNG drops (`scenarios/library.py`).

Evidence:
- noir-lab/scenarios/library.py:34-60
- noir-lab/applications/shop_service.py:155-185

Execution flow:
Applies `network_delay` or `network_loss` on `/external` and DB probes.

Runtime verification:
Passed in `lab/tests.py` and `breakpoint_campaign.py`.

Limitations:
Application-level sleep/drop simulation, not OS kernel `tc netem`.

Missing components:
Clear separation from real `tc netem` (already documented).

Dependencies:
`shop_service.py`, `scenarios/library.py`.

Recommended next action:
Maintain clear labeling as simulated network faults.

### M08 — CPU fault simulation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Supporting ML infrastructure

Description:
Simulates `worker_delay` (`worker_delayed_processing`, `worker_delay_ms=40` in `library.py`) and `simulated_workers` (`25 ms * workers` in `shop_service.py:151`) without burning real host CPU cores.

Evidence:
- noir-lab/scenarios/library.py:76-89 (`worker_delayed_processing`)
- noir-lab/applications/shop_service.py:151 (`simulated_workers`)

Execution flow:
Models worker/CPU contention via `time.sleep` delays.

Runtime verification:
Passed in `lab/tests.py` and `breakpoint_campaign.py`.

Limitations:
Does not actually saturate CPU cores (`cpu_stress` scenario is absent from `library.py`, using `worker_delay` / `simulated_workers` instead).

Missing components:
Optional real CPU burn mode in Dockerized `noir-lab` containers.

Dependencies:
`shop_service.py`, `library.py`.

Recommended next action:
Document clearly that Lab CPU contention is simulated via `time.sleep`, not CPU burn.

### M09 — Memory fault simulation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Simulates `memory_stress` (`resource_memory_pressure` scenario, `memory_mb=4`) and `defective_memory_leak` (`_leak_store` retaining `bytearray(131072)` blocks tracked via `tracemalloc`).

Evidence:
- noir-lab/scenarios/library.py:62-74
- noir-lab/applications/shop_service.py:60-120

Execution flow:
Allocates tracked bytearrays and measures memory growth.

Runtime verification:
Passed in `lab/tests.py`.

Limitations:
Bounded to small MBs (`4 MB`) for safe test execution.

Missing components:
None.

Dependencies:
`tracemalloc`, `shop_service.py`.

Recommended next action:
Keep bounded memory limits for test safety.

### M10 — Intermittent failure simulation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Supporting ML infrastructure

Description:
Implements `defective_intermittent_timeout` (`shop_service.py:42-48`) using seeded `random.Random(seed)` to trigger stochastic timeouts/failures.

Evidence:
- noir-lab/applications/shop_service.py:42-48,175-185
- noir-lab/scenarios/library.py:48-60 (`network_packet_loss`)

Execution flow:
Uses `self.rng` seeded per run for reproducible stochastic faults.

Runtime verification:
Passed in `lab/tests.py` (`extended` / `development` matrices).

Limitations:
Not explicitly tested against `breakpoint_campaign.py` for `inconclusive` handling in `lab/tests.py`.

Missing components:
Unit test exercising `defective_intermittent_timeout` in `breakpoint_campaign`.

Dependencies:
`random.Random`.

Recommended next action:
Add `lab/tests.py` coverage for intermittent variant in `breakpoint_campaign`.

### M11 — Controlled latency simulation

Implementation status: PRESENT
Verification status: VERIFIED_RUNTIME
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`shop_service.py` computes deterministic/seeded latency formulas (`2.0 + 25.0*workers + 0.25*delay_ms`, etc.) and sleeps `delay_ms / 1000.0`.

Evidence:
- noir-lab/applications/shop_service.py:138-210

Execution flow:
Used by both HTTP server endpoints (`LabExperimentRunner`) and direct dependency probes (`breakpoint_campaign.py`).

Runtime verification:
Verified via `python3 noir-lab/breakpoint_campaign.py` and `lab/tests.py`.

Limitations:
Fixed synthetic linear multipliers.

Missing components:
Non-linear queueing/tail-latency distribution simulation (e.g., lognormal).

Dependencies:
`time.sleep`, `shop_service.py`.

Recommended next action:
Consider adding a non-linear queueing-delay variant for harder ML/Explore benchmarks.

### M12 — Reproducible experiment seeds

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`LabExperimentRunner` (`runner.py`), `LabDatasetBuilder`, `breakpoint_campaign.py` (`seed`, `seed+1`), and `NoirPredictTrainer`/`NoirDetectTrainer` (`random_state=42`) all propagate deterministic seeds.

Evidence:
- backend/apps/lab/runner.py:90-140
- backend/apps/lab/dataset_builder.py:72,185
- noir-lab/breakpoint_campaign.py:35-44

Execution flow:
Seeds are persisted on `LabExperimentRun` and `LabDatasetVersion.seed`.

Runtime verification:
Passed in `lab/tests.py` and `python3 noir-lab/breakpoint_campaign.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
Python `random.Random`, `numpy` / `sklearn` `random_state`.

Recommended next action:
Keep seed persistence mandatory.

### M13 — Fault scenario catalog

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`noir-lab/scenarios/library.py` (`SCENARIO_LIBRARY_VERSION='1.0.0'`) defines 7 reproducible scenarios (`db_connection_interruption`, `cache_unavailable`, `network_dependency_delay`, `network_packet_loss`, `resource_memory_pressure`, `worker_delayed_processing`, `recovery_after_fault_removal`).

Evidence:
- noir-lab/scenarios/library.py:5-107 (`SCENARIOS`)

Execution flow:
Exposed via `GET /api/project/<id>/lab/scenarios/` and `noir lab scenarios`.

Runtime verification:
Passed in `lab/tests.py` and verified in `dev.sqlite3` `dormcare-lab-ds-v2` / `v3` (all 7 scenarios).

Limitations:
All scenarios inject a single fault type.

Missing components:
Combined/cascading multi-fault scenarios in `library.py`.

Dependencies:
`library.py`.

Recommended next action:
Add combined-fault scenarios to `SCENARIOS` (`v1.1.0`).

### M14 — Application variant catalog

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`noir-lab/applications/shop_service.py` defines 6 variants (`healthy_v1` + 5 `defective_*` variants) returned by `LabScenariosView`.

Evidence:
- noir-lab/applications/shop_service.py:17-48 (`VARIANT_DEFINITIONS`)
- backend/apps/lab/views.py:21-29 (`LabScenariosView`)

Execution flow:
Listed via API, CLI (`noir lab scenarios`), and `NoirLabWorkspace.tsx`.

Runtime verification:
Passed in `lab/tests.py` and verified in `dev.sqlite3` (all 6 variants).

Limitations:
Single application template (`shop_service`).

Missing components:
Additional application types.

Dependencies:
`VARIANT_DEFINITIONS`.

Recommended next action:
Keep variant catalog synchronized between `shop_service.py` and `LabScenariosView`.

### M15 — Smoke execution profile

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`smoke` profile in `backend/apps/lab/runner.py:26-31` executes 2 variants x 2 scenarios x 2 attempts (4 req/attempt, `steady`) = 8 runs.

Evidence:
- backend/apps/lab/runner.py:26-31 (`LAB_PROFILES['smoke']`)
- frontend/src/components/NoirLabWorkspace.tsx:84

Execution flow:
Default profile for `noir lab run` and `NoirLabWorkspace.tsx`.

Runtime verification:
Passed in `lab/tests.py` and recorded in `dev.sqlite3` (`dormcare-lab-ds`, 8 records).

Limitations:
Produces only 8 rows (too small to train `Noir-Predict` on its own).

Missing components:
UI note explaining `development`/`extended` profiles are needed for ML training.

Dependencies:
`LabExperimentRunner`.

Recommended next action:
Add profile selector (`smoke` / `development` / `extended`) in `NoirLabWorkspace.tsx`.

### M16 — Development execution profile

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Supporting ML infrastructure

Description:
`development` profile in `backend/apps/lab/runner.py:32-38` executes 5 variants x 5 scenarios x 4 attempts (6 req/attempt, `steady`) = 100 runs.

Evidence:
- backend/apps/lab/runner.py:32-38 (`LAB_PROFILES['development']`)
- cli/cmd/lab.go:88 (`--profile`)

Execution flow:
Selectable via `POST /lab/campaigns/` and `noir lab run --profile development`.

Runtime verification:
Static-verified in `runner.py` (`smoke` profile executed in `lab/tests.py`).

Limitations:
Not selectable in `NoirLabWorkspace.tsx` (hardcoded `profile: 'smoke'`).

Missing components:
Profile dropdown in `NoirLabWorkspace.tsx`.

Dependencies:
`LabExperimentRunner`.

Recommended next action:
Expose `development` and `extended` profiles in frontend `NoirLabWorkspace.tsx`.

### M17 — Larger training execution profiles

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Supporting ML infrastructure

Description:
`extended` profile in `backend/apps/lab/runner.py:39-46` executes 6 variants x 7 scenarios x 5 attempts (8 req/attempt, `bursty`) = 210 runs, **but** there is no profile explicitly named `training`, `extended` is not exposed in `NoirLabWorkspace.tsx`, and runs synchronously inside a single HTTP request (risking HTTP timeouts for larger matrices).

Evidence:
- backend/apps/lab/runner.py:39-46 (`LAB_PROFILES['extended']`)
- cli/cmd/lab.go:64 (`--timeout` default `300s`)

Execution flow:
Selectable via API or `noir lab run --profile extended --timeout 300`.

Runtime verification:
Static-verified in `runner.py`; `dev.sqlite3` contains 221 `LabExperimentRun` rows consistent with running larger matrices.

Limitations:
Synchronous execution in HTTP request handler limits scaling to 1000+ run training sweeps.

Missing components:
Async background worker execution for large training matrix sweeps.

Dependencies:
`LabExperimentRunner`, `LabCampaignRunView`.

Recommended next action:
Move `extended`/large Lab matrix runs to an async job queue.

### M18 — Automated scenario execution

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`LabExperimentRunner.run_matrix()` starts ephemeral local HTTP servers, runs baseline probes, applies faults, generates workloads (`workloads/generator.py`), clears faults, verifies recovery, ingests telemetry, and shuts down cleanly.

Evidence:
- backend/apps/lab/runner.py:90-240 (`run_matrix`, `_run_single_attempt`)
- noir-lab/workloads/generator.py:1-120

Execution flow:
Automates full matrix execution per `(variant, scenario, attempt)`.

Runtime verification:
Passed in `lab/tests.py` (`POST /api/project/1/lab/campaigns/ 201`).

Limitations:
Sequential single-threaded loop inside request handler.

Missing components:
None for local smoke/dev scale.

Dependencies:
`create_lab_server`, `run_workload`, `TelemetryIngestionPipeline`.

Recommended next action:
Keep automated server teardown in `finally` blocks.

### M19 — Experiment matrix generation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Generates full Cartesian experiment matrices over `variants x scenarios x 1..attempts` from profile presets or custom `--variants`/`--scenarios` lists.

Evidence:
- backend/apps/lab/runner.py:95-124
- cli/cmd/lab.go:61-92

Execution flow:
Expands Cartesian product and assigns deterministic `sequence_group_id` per `(variant, scenario, matrix_uid)`.

Runtime verification:
Passed in `lab/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`LabExperimentRunner`.

Recommended next action:
Maintain `sequence_group_id` grouping per `(variant, scenario)` sequence.

### M20 — Ground-truth labels

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`LabExperimentRun` persists `execution_outcome`, `assertion_passed`, `next_attempt_failure_label` (censored on last attempt), `anomaly_label`, `failure_class`, `recovery_label`, and `ground_truth_metadata` (kept strictly outside predictive `features`).

Evidence:
- backend/apps/lab/models.py:32-42
- backend/apps/lab/runner.py:203-216,351-388
- backend/apps/lab/dataset_builder.py:16-28

Execution flow:
Backfills `next_attempt_failure_label` across sequence attempts after sequence completes.

Runtime verification:
Passed in `lab/tests.py` and verified in `dev.sqlite3`.

Limitations:
Ground-truth labels come from Noir Lab simulator semantics, not human-verified production postmortems.

Missing components:
Human-labeled ground truth for real-world `TelemetryDatasetExport`s.

Dependencies:
`LabExperimentRun`, `LabDatasetBuilder`.

Recommended next action:
Keep strict separation between `features` and `ground_truth_metadata`.

### M21 — Automated training data generation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`LabDatasetBuilder.build_dataset()` transforms `LabExperimentRun` records into leakage-checked, versioned, split (`train`/`validation`/`calibration`/`test`/`unseen_variant`) `LabDatasetVersion` datasets.

Evidence:
- backend/apps/lab/dataset_builder.py:62-210
- backend/apps/lab/views.py:110-165

Execution flow:
Extracts causal temporal features + labels, checks `validate_records_no_leakage`, writes quality report & SHA-256 checksum.

Runtime verification:
Passed in `lab/tests.py` and verified in `dev.sqlite3` (`3` `LabDatasetVersion` rows).

Limitations:
Operates on `LabExperimentRun` only (separate from `TelemetryDatasetExport` for real runs).

Missing components:
Unified dataset builder supporting real + lab runs with provenance tags.

Dependencies:
`LabDatasetBuilder`, `LabDatasetVersion`.

Recommended next action:
Add provenance flag (`synthetic_lab` vs `real_telemetry`) in unified trainer.

### M22 — Integration with model training

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`NoirPredictTrainer.train_from_dataset()` and `NoirDetectTrainer.train_from_dataset()` train directly from `LabDatasetVersion` (via `POST /ml/models/train/` or `noir model train`).

Evidence:
- backend/apps/ml_models/predict_pipeline.py:187-368
- backend/apps/ml_models/detect_pipeline.py:57-249
- backend/apps/ml_models/views.py:116-143

Execution flow:
`ModelTrainView` picks specified `dataset_id` or latest `LabDatasetVersion` for the project.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3` (`RegisteredModel #1-#8`).

Limitations:
Models ONLY train on `LabDatasetVersion` (synthetic Noir Lab data), never on real `TelemetryDatasetExport`s.

Missing components:
Support training `Noir-Predict` & `Noir-Detect` from real-project `TelemetryDatasetExport`.

Dependencies:
`LabDatasetVersion`, `NoirPredictTrainer`, `NoirDetectTrainer`.

Recommended next action:
Add `TelemetryDatasetExport` ingestion support into `NoirPredictTrainer` and `NoirDetectTrainer`.

### M23 — Lab experiment history

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`LabExperimentRun` and `LabDatasetVersion` persist full Lab run and dataset history per project, retrievable via `GET /lab/datasets/` and `noir lab report`.

Evidence:
- backend/apps/lab/models.py:10-85
- backend/apps/lab/views.py:110-140
- cli/cmd/lab.go:185-202 (`noir lab report`)

Execution flow:
Lists dataset manifests; `LabExperimentRun` rows linked to `TestRun`.

Runtime verification:
Passed in `lab/tests.py` (`dev.sqlite3` has 221 `LabExperimentRun` rows and 3 `LabDatasetVersion` rows).

Limitations:
`noir lab report` and `GET /lab/datasets/` return dataset manifests rather than a dedicated `GET /lab/runs/` endpoint.

Missing components:
`GET /lab/runs/` endpoint for individual `LabExperimentRun` inspection.

Dependencies:
`LabExperimentRun`, `LabDatasetVersion`.

Recommended next action:
Add `GET /lab/runs/` list endpoint for inspecting individual Lab runs.

### M24 — Safe fixture cleanup

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`LabExperimentRunner` uses `try...finally` to `server.shutdown()`, `server.server_close()`, and `app.close()`, and `breakpoint_campaign.py` uses `contextlib.closing(LabApplicationState(...))` + `finally: app.clear_fault()` joining the worker thread.

Evidence:
- backend/apps/lab/runner.py:175-190
- noir-lab/breakpoint_campaign.py:42-56
- noir-lab/applications/shop_service.py:100-115 (`close()`)

Execution flow:
Guarantees SQLite handles, background worker threads, and bound localhost ports are cleaned up.

Runtime verification:
Passed in `lab/tests.py` and `python3 noir-lab/breakpoint_campaign.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`contextlib.closing`, `ThreadingHTTPServer`.

Recommended next action:
Keep `finally` cleanup invariants.

### M25 — Lab CLI integration

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`cli/cmd/lab.go` implements `scenarios`, `run`, `dataset build|validate|export`, `report`, and `breakpoint`, **but** `breakpoint` is uncommitted and absent from the prebuilt `./cli/noir` binary.

Evidence:
- cli/cmd/lab.go:12-240
- cli/cmd/intelligence_phases_test.go:25-35

Execution flow:
Communicates with `/api/project/<id>/lab/...`.

Runtime verification:
`scenarios`, `run`, `dataset` tested in `intelligence_phases_test.go`; `breakpoint` verified via `go run . lab --help` (missing in prebuilt `./cli/noir`).

Limitations:
Prebuilt `./cli/noir` binary is out of sync with `cli/cmd/lab.go`; `lab report` prints JSON array instead of summary.

Missing components:
Rebuild `cli/noir` and add tests for `lab breakpoint` and `lab report`.

Dependencies:
`cli/cmd/lab.go`, `apps.lab.urls`.

Recommended next action:
Run `make build` / `make install` after committing `cli/cmd/lab.go`.

### M26 — Lab backend API integration

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Exposes 6 endpoints under `/api/project/<id>/lab/`: `scenarios/` (GET), `breakpoint/` (POST), `campaigns/` (GET/POST), `datasets/` (GET/POST), `datasets/<id>/validate/` (POST), `datasets/<id>/export/` (GET).

Evidence:
- backend/apps/lab/urls.py:12-19
- backend/apps/lab/views.py:1-210
- backend/apps/lab/tests.py:1-208

Execution flow:
All endpoints enforce `ProjectScopedView` RBAC.

Runtime verification:
Passed in `lab/tests.py` (`manage.py test apps`).

Limitations:
`LabCampaignRunView.get` was noticed in `urls.py` (`GET/POST campaigns/`); breakpoint runs write `TestRun` rather than `LabExperimentRun`.

Missing components:
None critical.

Dependencies:
`apps.lab`.

Recommended next action:
Keep API schema documented.

### M27 — Lab frontend integration

Implementation status: BROKEN
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Conventional software automation

Description:
`NoirLabWorkspace.tsx` loads scenarios and datasets (`GET`), **but** its two action buttons (`Run Smoke Matrix` and `Build Dataset` at `L82-85,105-108`) omit `'Content-Type': 'application/json'` in `apiFetch` (returning DRF `415` in browser), and it does not expose `development`/`extended` profiles, `validate`, `export`, or `breakpoint`.

Evidence:
- frontend/src/components/NoirLabWorkspace.tsx:1-226
- frontend/src/pages/ProjectAnalyticsPage.tsx:148
- frontend/src/utils/api.ts:106-117

Execution flow:
Mounts inside `ProjectAnalyticsPage`; GETs succeed, POSTs send `text/plain` without `Content-Type: application/json`.

Runtime verification:
TypeScript lint passed; missing `Content-Type` header on `POST` calls confirmed by static inspection of `NoirLabWorkspace.tsx:82-85,105-108` + `api.ts:106-117`.

Limitations:
Browser `POST` buttons fail with DRF HTTP `415`; missing `development`/`extended` profiles and `breakpoint` launcher.

Missing components:
Add `'Content-Type': 'application/json'` + `checkAndRefreshToken()` and expose profile selector & breakpoint runner.

Dependencies:
`NoirLabWorkspace.tsx`, `apiFetch`.

Recommended next action:
Fix `Content-Type: application/json` in `NoirLabWorkspace.tsx` immediately.

### M28 — Clear distinction between simulated and real measurements

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`environment='lab-local'`, `suite_name='lab::...'`, `LabExperimentRun` vs `ExecutionTelemetrySummary` / `TestingCampaign`, explicit doc notes in `docs/lab-breakpoint-campaigns.md:48-50`, and `LabExperimentRunner` rejection of `'prod'` clearly separate Lab simulations from real measurements.

Evidence:
- backend/apps/lab/runner.py:101-102
- backend/apps/lab/models.py:10-85
- docs/lab-breakpoint-campaigns.md:48-50

Execution flow:
Enforces `lab-local` isolation and keeps `LabDatasetVersion` separate from `TelemetryDatasetExport`.

Runtime verification:
Passed in `lab/tests.py`.

Limitations:
Both `LabExperimentRunner` and `LabBreakpointView` still insert rows into `projects_testrun`, inflating `TestRun` counts (e.g., `226` of `231` `TestRun`s in `dev.sqlite3` are Lab runs!).

Missing components:
UI filter toggle in `TestHistoryAnalytics.tsx` to hide/separate `lab-local` runs from real project test runs.

Dependencies:
`TestRun`, `TestHistoryAnalytics.tsx`.

Recommended next action:
Add `lab-local` vs real-run filter in `TestHistoryAnalytics.tsx`.

### Category N — Telemetry and dataset infrastructure

### N01 — Structured telemetry collection

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`TelemetryIngestionPipeline` (`apps/telemetry/pipeline.py`) ingests versioned (`schema_version='1.0.0'`) observations (`HTTP`, `SYSTEM`, `DB`, `DEPENDENCY`, `WORKER`, `FAULT`, `OTEL`) with quality status tracking (`MEASURED`, `UNAVAILABLE`, `COLLECTION_FAILED`, `INVALID`, `INCOMPLETE_WINDOW`).

Evidence:
- backend/apps/telemetry/models.py:12-149
- backend/apps/telemetry/contracts.py:1-239
- backend/apps/telemetry/pipeline.py:1-540
- backend/apps/telemetry/tests.py (6 tests)

Execution flow:
`POST /api/project/<id>/telemetry/ingest/` validates contracts, deduplicates via `idempotency_key`, builds `ObservationWindowRecord`s and `ExecutionTelemetrySummary`.

Runtime verification:
Passed in `telemetry/tests.py` (`manage.py test apps`; benchmark logged `10-probe batch ingest duration: 127.61 ms`).

Limitations:
In `dev.sqlite3`, `telemetry_telemetryobservation` has 2394 rows and `telemetry_executiontelemetrysummary` has 225 rows, mostly from Lab and campaigns.

Missing components:
None critical.

Dependencies:
`apps.telemetry`.

Recommended next action:
Keep strict `quality_status` non-fabrication rules.

### N02 — Collection of execution outcomes

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`TestRun.status`, `TestCaseResult.outcome`, `RegressionExecution`, `ExecutionAttempt.assertion_outcome`, and `LabExperimentRun.execution_outcome` persist standardized execution outcomes (`passed`, `failed`, `error`, `skipped`, `cancelled`).

Evidence:
- backend/apps/projects/models.py:77-122
- backend/apps/campaigns/models.py:145-190
- backend/apps/telemetry/dataset_export.py:85-100

Execution flow:
Recorded across CLI runners and Lab executions.

Runtime verification:
Passed in `telemetry/tests.py` and `campaigns/tests.py`.

Limitations:
Bug in `cli/cmd/test.go:77-86` and `cli/cmd/run.go:259-268`: both omit `'status'` when posting to `/api/project/test-runs/`, causing backend (`projects/views.py:240`) to store failed `noir test`/`noir run` runs as `status='passed'`!

Missing components:
Send explicit `'status': 'passed'|'failed'` in `cli/cmd/test.go` and `cli/cmd/run.go`.

Dependencies:
`cli/cmd/test.go`, `cli/cmd/run.go`, `TestRunListCreateView`.

Recommended next action:
Fix missing `status` field in `cli/cmd/test.go` and `cli/cmd/run.go`.

### N03 — Collection of execution durations

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Collects `TestRun.duration_ms`, `TestCaseResult.duration_ms`, `execution_duration_ms` in Go `telemetry.CollectRunnerExecutionObservations`, HTTP latency percentiles in `ObservationWindowRecord`, and `recovery_duration_s`.

Evidence:
- cli/internal/telemetry/collector.go:50-75
- backend/apps/telemetry/models.py:63-149
- backend/apps/telemetry/pipeline.py:160-350

Execution flow:
CLI measures duration in ms and ingests into `TelemetryIngestView`.

Runtime verification:
Passed in `telemetry/tests.py` and `cli/internal/telemetry/collector_test.go`.

Limitations:
None.

Missing components:
None.

Dependencies:
`cli/internal/telemetry`, `apps.telemetry`.

Recommended next action:
Keep explicit `UNAVAILABLE` if duration cannot be measured.

### N04 — Collection of fault settings

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Stores fault type, target, duration, and validated parameters in `FaultInjection.config`, `ActiveFaultLease.fault_config`, `ExecutionTelemetrySummary.fault_telemetry`, and `LabExperimentRun`.

Evidence:
- backend/apps/projects/models.py:145-192
- backend/apps/campaigns/models.py:195-240
- backend/apps/telemetry/models.py:122 (`fault_telemetry`)

Execution flow:
`TelemetryIngestionPipeline` extracts `fault_type`, `fault_intensity`, and `fault_duration_s` into `ExecutionTelemetrySummary.fault_telemetry`.

Runtime verification:
Passed in `telemetry/tests.py` and `campaigns/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`apps.telemetry`, `apps.campaigns`, `apps.projects`.

Recommended next action:
Ensure `fault_telemetry` captures multi-parameter faults when added.

### N05 — Collection of resource metrics

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Supporting ML infrastructure

Description:
Backend `ExecutionTelemetrySummary.system_metrics` models both `runner` and `target` CPU/memory stats, **but** in real CLI execution (`cli/internal/telemetry/collector.go:88-96`), `target_cpu_percent` is explicitly marked `UNAVAILABLE` and `target_memory_mb` is not collected from Docker during `noir regression` / `noir campaign run`.

Evidence:
- cli/internal/telemetry/collector.go:55-96
- backend/apps/telemetry/models.py:110-115 (`system_metrics`)

Execution flow:
Go CLI measures `runner_memory_mb` (`runtime.MemStats`) and `runner_available_memory_mb` (`/proc/meminfo`), while `target_*` metrics are only populated in Noir Lab or OTel/explicit test payloads.

Runtime verification:
Passed in `collector_test.go` and `telemetry/tests.py`.

Limitations:
Target container CPU and memory metrics are missing during real CLI regression/campaign runs.

Missing components:
Live `docker stats --no-stream` collector in `cli/internal/telemetry/collector.go` when a container target is active.

Dependencies:
`cli/internal/docker`, `cli/internal/telemetry`.

Recommended next action:
Collect real target container CPU/memory via `docker stats` in Go CLI.

### N06 — Collection of dependency metrics

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Supporting ML infrastructure

Description:
`ExecutionTelemetrySummary` stores `db_metrics` and `dependency_metrics` JSONFields and `TelemetryIngestionPipeline` accepts `DB` and `DEPENDENCY` observation sources, **but** neither the Go CLI nor `FaultInjection` automatically collects DB/dependency metrics outside Noir Lab or user-pushed OTel payloads.

Evidence:
- backend/apps/telemetry/models.py:114-118
- backend/apps/telemetry/contracts.py:15-30
- cli/internal/telemetry/collector.go (collects runner/exec only)

Execution flow:
Schema and ingestion pipeline support `DB` and `DEPENDENCY` metrics; real CLI collectors do not emit them.

Runtime verification:
Passed in `telemetry/tests.py`.

Limitations:
Unused in real CLI runs unless user application pushes OTel spans/metrics.

Missing components:
OTel receiver / auto-instrumentation guide for target apps.

Dependencies:
`apps.telemetry`, `otel.py`.

Recommended next action:
Document and wire OTLP ingestion from target apps during `noir campaign run`.

### N07 — Collection of retry sequences

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Supporting ML infrastructure

Description:
`ExecutionAttempt` stores `attempt_number` and `infra_retry_number`, `TestRun` stores `series`/`attempt`, and `LabExperimentRun` tracks `attempt_number` within `sequence_group_id`, **but** `infra_retry_number` is not exported into `TelemetryDatasetExport` or `LabDatasetVersion` features.

Evidence:
- backend/apps/campaigns/models.py:160-175
- backend/apps/projects/models.py:85-95
- backend/apps/telemetry/features.py:135-149

Execution flow:
Sequence order is preserved via `series` / `sequence_group_id` and `attempt_number`.

Runtime verification:
Passed in `campaigns/tests.py` and `telemetry/tests.py`.

Limitations:
Retry counts (`infra_retry_number`) are not surfaced into ML feature dictionaries.

Missing components:
Include retry counts in `TemporalFeatureExtractor` and `TelemetryDatasetExport`.

Dependencies:
`ExecutionAttempt`, `TemporalFeatureExtractor`.

Recommended next action:
Add `infra_retry_count` to `TemporalFeatureExtractor`.

### N08 — Collection of application version information

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Supporting ML infrastructure

Description:
Collects Git `commit` SHA and `dirty` flag on `TestRun` and `TestingCampaign`, and `commit_sha` on `TelemetryBaseline` and `ExecutionTelemetrySummary`, **but** does not collect semantic app version tags or container image digests.

Evidence:
- backend/apps/projects/models.py:85-95 (`TestRun.commit`, `dirty`)
- backend/apps/telemetry/models.py:102,158

Execution flow:
CLI injects `git rev-parse HEAD` and `git status --porcelain` into run records.

Runtime verification:
Passed in `telemetry/tests.py` and `regression_test.go`.

Limitations:
Container image digest / semver release tag is not recorded.

Missing components:
Record Docker image ID/digest in `TestRun` / `ExecutionTelemetrySummary`.

Dependencies:
`git`, `cli/internal/docker`.

Recommended next action:
Capture container image SHA256 in `noir run` and `noir fault` telemetry.

### N09 — Collection of environment information

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Records `environment` across `TestRun`, `TestingCampaign`, `ExecutionTelemetrySummary`, `TelemetryBaseline`, `LabExperimentRun`, `AnomalyEvent`, and `PullRequestTestSelection`, plus OS/arch default in CLI.

Evidence:
- backend/apps/telemetry/models.py:101,157
- cli/cmd/regression.go:448 (`runtime.GOOS + '-' + runtime.GOARCH`)

Execution flow:
All telemetry and baseline queries partition strictly by `environment`.

Runtime verification:
Passed in `telemetry/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`apps.telemetry`, `apps.projects`.

Recommended next action:
Keep strict environment partitioning in baseline comparisons.

### N10 — Collection of failure labels

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`LabExperimentRun` records `next_attempt_failure_label`, `anomaly_label`, `failure_class`, `recovery_label`, and `TelemetryDatasetExport` derives `next_attempt_failure`, `assertion_passed`, and `label_censored` from subsequent `TestRun` outcomes.

Evidence:
- backend/apps/lab/models.py:32-42
- backend/apps/telemetry/dataset_export.py:80-115

Execution flow:
Computes binary failure labels cleanly while marking censored trailing steps.

Runtime verification:
Passed in `lab/tests.py` and `telemetry/tests.py`.

Limitations:
Real `ExecutionTelemetrySummary` exports lack human-verified `failure_class` and `anomaly_label` ground truth.

Missing components:
Operator labeling UI for real `AnomalyEvent` / failure classes.

Dependencies:
`LabExperimentRun`, `TelemetryDatasetExporter`.

Recommended next action:
Allow operators to label `FailureGroups` / `ExecutionAttempt` failures with `failure_class`.

### N11 — Historical telemetry storage

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Persists raw `TelemetryObservation`, aggregated `ObservationWindowRecord`, `ExecutionTelemetrySummary`, `TelemetryBaseline`, `BaselineComparison`, and `StructuredLogEvent` in SQL.

Evidence:
- backend/apps/telemetry/models.py:12-239

Execution flow:
`dev.sqlite3` contains 2394 `TelemetryObservation`, 666 `ObservationWindowRecord`, 225 `ExecutionTelemetrySummary`, and 6 `BaselineComparison` rows.

Runtime verification:
Passed in `telemetry/tests.py`.

Limitations:
SQLite/Postgres row-per-observation storage may need retention pruning or partitioning under high-throughput production traffic.

Missing components:
Retention policy / archival job for old `TelemetryObservation` rows.

Dependencies:
Django DB.

Recommended next action:
Add retention TTL or aggregation compaction for `TelemetryObservation`.

### N12 — Automatic dataset building

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`LabDatasetBuilder.build_dataset()` (`POST /api/project/<id>/lab/datasets/` or `noir lab dataset build`) builds versioned, leakage-checked ML datasets from `LabExperimentRun`s.

Evidence:
- backend/apps/lab/dataset_builder.py:62-210
- backend/apps/lab/views.py:110-140
- cli/cmd/lab.go:105-137

Execution flow:
Automatically joins `LabExperimentRun` + `ExecutionTelemetrySummary`, enforces leakage validation, splits groups chronologically, and persists `LabDatasetVersion`.

Runtime verification:
Passed in `lab/tests.py` (`dev.sqlite3` has 3 `LabDatasetVersion` rows).

Limitations:
Manual trigger (API/CLI/button); does not auto-rebuild on matrix completion, and applies only to Lab runs.

Missing components:
Equivalent dataset builder creating trainable splits from real `TelemetryDatasetExport`.

Dependencies:
`LabDatasetBuilder`.

Recommended next action:
Add a `TelemetryDatasetBuilder` producing `LabDatasetVersion`-compatible splits from real runs.

### N13 — Dataset export

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Both `LabDatasetExportView` (`GET /lab/datasets/<id>/export/?export_format=jsonl|csv`) and `TelemetryDatasetExportView` (`POST /telemetry/datasets/export/`) export JSONL and CSV datasets with SHA-256 checksums.

Evidence:
- backend/apps/lab/dataset_builder.py:212-253
- backend/apps/telemetry/dataset_export.py:1-173
- cli/cmd/lab.go:160-183 (`noir lab dataset export`)
- frontend/src/components/TelemetryWorkspace.tsx:180-220

Execution flow:
Exports in-memory JSONL/CSV payloads and records `TelemetryDatasetExport` manifests (for telemetry) or `LabDatasetVersion.checksum_sha256`.

Runtime verification:
Passed in `lab/tests.py` and `telemetry/tests.py`.

Limitations:
`TelemetryDatasetExport` manifest is persisted (`dev.sqlite3` has 0 rows), while file contents are streamed ephemerally (not archived on disk/S3).

Missing components:
Optional S3/blob export archive for reproducible external re-download.

Dependencies:
`LabDatasetExportView`, `TelemetryDatasetExportView`.

Recommended next action:
Keep SHA-256 export manifests.

### N14 — Dataset versioning

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`LabDatasetVersion` auto-increments integer `version` per `(project, name)` with `dataset_uid` UUID, `feature_schema_version`, `label_schema_version`, and `checksum_sha256`.

Evidence:
- backend/apps/lab/models.py:48-85 (`LabDatasetVersion`)
- backend/apps/lab/dataset_builder.py:165-205

Execution flow:
Unique per `(project, name, version)` with immutable records JSON.

Runtime verification:
Passed in `lab/tests.py`.

Limitations:
`TelemetryDatasetExport` has `dataset_uid` and `digest_sha256` but no auto-incrementing `(project, name, version)`.

Missing components:
Named versioning on `TelemetryDatasetExport`.

Dependencies:
`LabDatasetVersion`.

Recommended next action:
Add version numbering to `TelemetryDatasetExport`.

### N15 — Dataset lineage

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`LabDatasetVersion` tracks `source_campaign_ids`, `source_execution_ids`, `scenario_library_version`, `feature_schema_version`, `label_schema_version`, `seed`, and `RegisteredModel.dataset_version` links every trained model back to its exact `LabDatasetVersion`.

Evidence:
- backend/apps/lab/models.py:52-75
- backend/apps/ml_models/models.py:53 (`RegisteredModel.dataset_version`)
- backend/apps/telemetry/models.py:220-239 (`TelemetryDatasetExport.source_run_ids`)

Execution flow:
Full lineage chain from `LabExperimentRun` / `TestRun` -> `LabDatasetVersion` -> `RegisteredModel` -> `AdaptiveDecisionRecord`.

Runtime verification:
Passed in `lab/tests.py`, `telemetry/tests.py`, and `ml_models/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`LabDatasetVersion`, `RegisteredModel`, `TelemetryDatasetExport`.

Recommended next action:
Expose dataset lineage links in `ModelRegistryWorkspace.tsx`.

### N16 — Dataset schema validation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`validate_records_no_leakage` (`lab/dataset_builder.py:29-56`) and `TelemetryDatasetExport` / `NoirPredictVectorizer` validate required schemas (`feature_schema_version='1.0.0'`, `label_schema_version='1.0.0'`), numeric finiteness, and partition integrity.

Evidence:
- backend/apps/lab/dataset_builder.py:29-56
- backend/apps/lab/views.py:142-160 (`LabDatasetValidateView`)
- backend/apps/telemetry/contracts.py:1-239

Execution flow:
`POST /lab/datasets/<id>/validate/` re-runs leakage and schema validation on stored datasets.

Runtime verification:
Passed in `lab/tests.py`.

Limitations:
Not wired into `NoirLabWorkspace.tsx` UI.

Missing components:
Validate button in `NoirLabWorkspace.tsx`.

Dependencies:
`LabDatasetValidateView`.

Recommended next action:
Add dataset validation & export buttons in `NoirLabWorkspace.tsx`.

### N17 — Missing-value handling

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
Preserves `None` (null) for unmeasured metrics across telemetry & datasets, and `NoirPredictVectorizer` performs train-median imputation + binary `{col}__missing` indicators (`predict_pipeline.py:123-133`); `NoirDetectTrainer` uses train-normal median imputation.

Evidence:
- backend/apps/telemetry/contracts.py:1-60
- backend/apps/ml_models/predict_pipeline.py:123-133
- backend/apps/ml_models/detect_pipeline.py:140-156

Execution flow:
Never coerces missing metrics to `0.0` at collection time; imputes explicitly inside ML preprocessors.

Runtime verification:
Passed in `telemetry/tests.py` and `ml_models/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`NoirPredictVectorizer`, `NoirDetectTrainer`.

Recommended next action:
Keep explicit null-preservation and missingness indicators.

### N18 — Feature engineering

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`TemporalFeatureExtractor` (`telemetry/features.py:34-159`) engineers rolling historical failure frequencies, consecutive pass streaks, baseline latency deviations, timeout frequencies, memory growth slopes, CPU variation, error-rate trends, and recovery durations.

Evidence:
- backend/apps/telemetry/features.py:34-159 (`TemporalFeatureExtractor`)
- backend/apps/telemetry/views.py:220-235 (`RunFeaturesView`)
- backend/apps/ml_models/predict_pipeline.py:58-166

Execution flow:
Computes temporal aggregates strictly before `prediction_timestamp`.

Runtime verification:
Passed in `telemetry/tests.py`.

Limitations:
`LabExperimentRunner` builds some current-attempt features directly in `runner.py:338-350`, whereas `coordinator.py` merges `TemporalFeatureExtractor` + `measurements`.

Missing components:
Unify current-attempt + historical feature construction in one shared extractor function.

Dependencies:
`TemporalFeatureExtractor`, `ExecutionTelemetrySummary`.

Recommended next action:
Extract a single shared `build_inference_features(run, ...)` helper used by Lab, Campaigns, and `LoopReview`.

### N19 — Feature consistency between training and inference

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Supporting ML infrastructure

Description:
`NoirPredictPredictor` and `NoirDetectTrainer` enforce `feature_schema_version == '1.0.0'` and reuse the exact `NoirPredictVectorizer` stats stored in `artifact_json`, **but** training data builds `feat_dict` in `lab/runner.py:338-350` while live campaign inference builds `feat_dict` in `campaigns/coordinator.py:854-869` (which omits `attempt_number`, `current_timeout_count`, `current_throughput_rps`!).

Evidence:
- backend/apps/ml_models/predict_pipeline.py:435-444 (`FEATURE_SCHEMA_MISMATCH`)
- backend/apps/lab/runner.py:338-350 (populates `attempt_number`, `current_timeout_count`, `current_throughput_rps`)
- backend/apps/campaigns/coordinator.py:854-869 (omits them!)

Execution flow:
Schema version matches, but live campaign inference leaves `attempt_number`, `current_timeout_count`, and `current_throughput_rps` as `None` (triggering `__missing` indicators / median imputation).

Runtime verification:
Passed in `ml_models/tests.py`; skew discovered by static comparison of `runner.py` vs `coordinator.py`.

Limitations:
Training-serving feature skew on `attempt_number`, `current_timeout_count`, and `current_throughput_rps` during live campaigns.

Missing components:
Populate `attempt_number`, `current_timeout_count`, and `current_throughput_rps` in `coordinator.py:861-869` from `item`/`ExecutionTelemetrySummary`.

Dependencies:
`lab/runner.py`, `campaigns/coordinator.py`, `TemporalFeatureExtractor`.

Recommended next action:
Fix training-serving feature skew in `campaigns/coordinator.py:861-869`.

### N20 — Dataset leakage detection

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`validate_records_no_leakage` (`lab/dataset_builder.py:29-56`) checks duplicate `lab_run_id`s, missing records, `FORBIDDEN_LEAKY_FEATURE_KEYS` in `features`, and cross-partition `sequence_group_id` overlaps, and `NoirPredictTrainer` / `NoirDetectTrainer` refuse datasets failing this check.

Evidence:
- backend/apps/lab/dataset_builder.py:16-56
- backend/apps/ml_models/predict_pipeline.py:200-201
- backend/apps/lab/tests.py:140-185

Execution flow:
Persists `leakage_check_passed` and `leakage_findings` on `LabDatasetVersion`.

Runtime verification:
Passed in `lab/tests.py` and `ml_models/tests.py`.

Limitations:
Applies to `LabDatasetVersion`; `TelemetryDatasetExport` uses `TemporalFeatureExtractor` (`created_at__lt`) but doesn't run `validate_records_no_leakage`.

Missing components:
Run `validate_records_no_leakage` on `TelemetryDatasetExport` too.

Dependencies:
`LabDatasetBuilder`, `validate_records_no_leakage`.

Recommended next action:
Apply `validate_records_no_leakage` to any future real-data trainer.

### N21 — Duplicate sample handling

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`TelemetryObservation` enforces unique `(project, idempotency_key)`, `LabDatasetBuilder` checks duplicate `lab_run_id`s and deduplicates by sequence order, and `TestRun` enforces unique `(project, commit, environment, series, attempt)`.

Evidence:
- backend/apps/telemetry/models.py:55-58
- backend/apps/lab/dataset_builder.py:34-40
- backend/apps/projects/models.py:104-110

Execution flow:
Prevents duplicate telemetry rows or duplicate dataset samples across partitions.

Runtime verification:
Passed in `telemetry/tests.py`, `lab/tests.py`, `test_case_history.py`.

Limitations:
Note: `LabExperimentRunner` re-runs on the same project append new `LabExperimentRun`s with new `sequence_group_id`s (which is intentional for larger datasets, though identical seed+scenario+variant runs could yield near-identical trajectories if `seed` isn't varied).

Missing components:
Warning in `quality_report` if identical `(seed, variant, scenario)` matrices are combined.

Dependencies:
`TelemetryObservation`, `LabDatasetBuilder`.

Recommended next action:
Warn when combining multiple `LabExperimentRun`s created with the exact same `seed`.

### N22 — Grouped or chronological dataset splitting

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`LabDatasetBuilder.build_dataset()` sorts `sequence_group_id`s chronologically by first `created_at` and splits entire groups sequentially into `train` (<55%), `validation` (<72%), `calibration` (<85%), and `test` (>=85%), plus optional `unseen_variant` holdout.

Evidence:
- backend/apps/lab/dataset_builder.py:79-118

Execution flow:
Guarantees chronological ordering and zero group-splitting leakage.

Runtime verification:
Passed in `lab/tests.py`.

Limitations:
When a project has multiple Lab runs with small group counts, `calibration`/`test` splits can still be small or single-class (as occurred in `dormcare-lab-ds-v2`: `test_samples=4, positive_count=0`).

Missing components:
Stratified/class-presence checks on chronological test/calibration splits or minimum group counts.

Dependencies:
`LabDatasetBuilder`.

Recommended next action:
Warn in `quality_report` when `test` or `calibration` splits lack positive or negative samples.

### N23 — Prevention of run-level and project-level leakage

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Run-level leakage is prevented by grouping on `sequence_group_id` (`lab/dataset_builder.py`) and strict `created_at__lt` (`telemetry/features.py`); project-level leakage is prevented by scoping all datasets, baselines, and `RegisteredModel`s strictly to `project`.

Evidence:
- backend/apps/lab/dataset_builder.py:79-118
- backend/apps/telemetry/features.py:41-44
- backend/apps/ml_models/predict_pipeline.py:198,415

Execution flow:
Cross-project dataset or model access raises `NoirPredictTrainingError` / HTTP 404/403.

Runtime verification:
Passed in `lab/tests.py` and `ml_models/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`LabDatasetBuilder`, `ProjectScopedView`.

Recommended next action:
Preserve strict project isolation.

### N24 — Class distribution reporting

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`LabDatasetBuilder` computes `class_distribution` (`positive_next_failures`, `negative_next_failures`, `censored_next_failures`, `anomaly_abnormal`, `anomaly_normal`, `failure_classes`) and `TelemetryDatasetExport` summarizes outcome counts.

Evidence:
- backend/apps/lab/dataset_builder.py:170-185 (`quality_report['class_distribution']`)
- backend/apps/telemetry/dataset_export.py:125-145

Execution flow:
Stored in `LabDatasetVersion.quality_report`.

Runtime verification:
Passed in `lab/tests.py` and `telemetry/tests.py`.

Limitations:
Per-partition class distribution (`train` vs `test` positives) is not printed in `quality_report` (only global counts).

Missing components:
Per-partition class balance summary inside `quality_report`.

Dependencies:
`LabDatasetBuilder`.

Recommended next action:
Add per-partition positive/negative counts to `LabDatasetVersion.quality_report`.

### N25 — Dataset quality reporting

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`LabDatasetBuilder` generates `quality_report` (total records, missingness counts, partition counts, class distribution, leakage status) and `TelemetryQualityView` computes project telemetry completeness and unavailable-metric counts.

Evidence:
- backend/apps/lab/dataset_builder.py:165-190
- backend/apps/telemetry/views.py:200-220 (`TelemetryQualityView`)
- frontend/src/components/TelemetryWorkspace.tsx:1-398

Execution flow:
Exposed via `GET /telemetry/quality/` and `LabDatasetVersion.quality_report`.

Runtime verification:
Passed in `lab/tests.py` and `telemetry/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`TelemetryQualityView`, `LabDatasetBuilder`.

Recommended next action:
Surface `LabDatasetVersion.quality_report` warnings in `NoirLabWorkspace.tsx`.

### N26 — Handling of censored observations

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Both `LabExperimentRunner` and `TelemetryDatasetExporter` explicitly mark trailing sequence runs or non-terminal outcomes with `label_censored=True` and `next_attempt_failure=None`.

Evidence:
- backend/apps/lab/runner.py:364,379-388
- backend/apps/telemetry/dataset_export.py:85-100

Execution flow:
Excluded cleanly from supervised binary training/evaluation while kept for anomaly/sequence accounting.

Runtime verification:
Passed in `lab/tests.py` and `telemetry/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`LabExperimentRunner`, `TelemetryDatasetExporter`.

Recommended next action:
Maintain censoring discipline.

### N27 — Real-world dataset ingestion

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Supporting ML infrastructure

Description:
`TelemetryIngestionPipeline` (`POST /telemetry/ingest/`) and `JUnitImport` ingest real-world telemetry/OTel/JUnit observations and `TelemetryDatasetExportView` exports CSV/JSONL, **but** no pipeline trains `Noir-Predict` or `Noir-Detect` on `TelemetryDatasetExport`s or ingests external third-party datasets.

Evidence:
- backend/apps/telemetry/views.py:43-85,235-274
- backend/apps/telemetry/otel.py:1-137
- backend/apps/telemetry/dataset_export.py:1-173

Execution flow:
Real execution telemetry is stored and exportable, but ML trainers only accept `LabDatasetVersion`.

Runtime verification:
Passed in `telemetry/tests.py`.

Limitations:
Real-world telemetry cannot yet be fed directly into `ModelTrainView`.

Missing components:
Adapter converting `ExecutionTelemetrySummary` + `TestRun` into `LabDatasetVersion`-equivalent training datasets.

Dependencies:
`apps.telemetry`, `apps.ml_models`.

Recommended next action:
Add `POST /ml/models/train/` option to train from `TelemetryDatasetExport`.

### N28 — Separation of synthetic and real datasets

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Synthetic Lab datasets live in `LabDatasetVersion` (sourced from `LabExperimentRun`, `environment='lab-local'`), while real telemetry exports live in `TelemetryDatasetExport` (sourced from `ExecutionTelemetrySummary`, excluding or tagging `lab-local`).

Evidence:
- backend/apps/lab/models.py:10-85
- backend/apps/telemetry/models.py:220-239
- backend/apps/telemetry/dataset_export.py:45-65 (`environment` filter)

Execution flow:
Distinct models, tables, and API routes keep synthetic Lab and real project datasets separated.

Runtime verification:
Passed in `lab/tests.py` and `telemetry/tests.py`.

Limitations:
`TelemetryDatasetExport` does not automatically exclude `environment='lab-local'` if called without an `environment` filter (because `LabExperimentRunner` also writes `ExecutionTelemetrySummary` rows!).

Missing components:
Explicit `exclude_lab_synthetic=True` default filter in `TelemetryDatasetExporter`.

Dependencies:
`TelemetryDatasetExporter`, `LabExperimentRunner`.

Recommended next action:
Add `source_kind` (`real` vs `lab_synthetic`) on `ExecutionTelemetrySummary` and filter `lab-local` out of real exports by default.

### N29 — Privacy-aware telemetry collection

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`StructuredLogEvent` and `otel.py` enforce `ALLOWED_ATTRIBUTE_KEYS` allowlisting and `redact_sensitive()` stripping secrets, tokens, URLs, emails, and IPv4s, plus length truncation.

Evidence:
- backend/apps/telemetry/contracts.py:79-100 (`ALLOWED_ATTRIBUTE_KEYS`)
- backend/apps/telemetry/otel.py:15-40,100-137
- backend/apps/intelligence/redaction.py:1-21 (`redact_sensitive`)

Execution flow:
Filters attributes and scrubs PII/secrets before persisting log events.

Runtime verification:
Passed in `telemetry/tests.py` and `intelligence/tests.py`.

Limitations:
`TestRun.logs` from `noir test`/`noir run` and `FaultInjectionLog.message` do not always pass through `redact_sensitive()` before storage.

Missing components:
Apply `redact_sensitive()` in `TestRunListCreateView` and `ProjectFaultLogsBatchAPIView`.

Dependencies:
`redact_sensitive`, `ALLOWED_ATTRIBUTE_KEYS`.

Recommended next action:
Run `redact_sensitive()` over `TestRun.logs` and `FaultInjectionLog` on ingest.

### N30 — Reproducible dataset construction

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`LabDatasetBuilder` sorts inputs deterministically, records `seed`, `inclusion_criteria`, `exclusion_criteria`, `partitions`, and `checksum_sha256`, and `TelemetryDatasetExport` records `digest_sha256` and `source_run_ids`.

Evidence:
- backend/apps/lab/dataset_builder.py:62-210
- backend/apps/telemetry/dataset_export.py:140-170

Execution flow:
Rebuilding with identical `LabExperimentRun` IDs and `seed` yields identical partitions and records.

Runtime verification:
Passed in `lab/tests.py` and `telemetry/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`LabDatasetBuilder`, `hashlib.sha256`.

Recommended next action:
Keep deterministic ordering and checksum hashing.

### Category O — Machine learning training infrastructure

### O01 — Local model training pipeline

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`NoirPredictTrainer` (`LogisticRegression`) and `NoirDetectTrainer` (`IsolationForest`) train locally on CPU using `scikit-learn` and `numpy` from `LabDatasetVersion`.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:187-368
- backend/apps/ml_models/detect_pipeline.py:57-249
- backend/apps/ml_models/views.py:116-143 (`ModelTrainView`)

Execution flow:
`POST /api/project/<id>/ml/models/train/` runs preprocessing, training, evaluation, and persists `RegisteredModel`.

Runtime verification:
Passed in `ml_models/tests.py` (`manage.py test apps`) and verified by 8 `RegisteredModel` rows in `dev.sqlite3`.

Limitations:
Trains synchronously inside Django HTTP request; consumes `LabDatasetVersion` only (not real `TelemetryDatasetExport`).

Missing components:
Async training worker and real-telemetry dataset support.

Dependencies:
`scikit-learn==1.9.1`, `numpy==2.5.5`, `LabDatasetVersion`.

Recommended next action:
Support training on real-project `TelemetryDatasetExport` and background job execution.

### O02 — Automated feature preparation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
`NoirPredictVectorizer` (median imputation, standardization, missingness indicators, one-hot encoding) and `NoirDetectTrainer` median imputer prepare features strictly from the `train` split.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:58-166
- backend/apps/ml_models/detect_pipeline.py:140-163

Execution flow:
Vectorizer statistics are saved inside `artifact_json` for identical serving transformation.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
None in preprocessing.

Missing components:
None.

Dependencies:
`numpy`.

Recommended next action:
Preserve train-only fitting.

### O03 — Configurable training parameters

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Classical machine learning

Description:
`NoirPredictTrainer` accepts `c_candidates` (`(0.1, 0.5, 1.0, 2.0, 5.0)`), `NoirDetectTrainer` accepts `contamination` (`0.05`), and `ModelTrainView` forwards `dataset_id`, `name`, `capability`, `contamination` — **but** CLI `noir model train` only exposes `--capability`, `--name`, and `--dataset-id` (no `--contamination` or `--c-candidates`), and `ModelTrainView` doesn't pass `c_candidates`.

Evidence:
- backend/apps/ml_models/views.py:116-143
- cli/cmd/ml_commands.go:48-81 (`trainCmd`)

Execution flow:
Most hyperparameters are defaults inside the trainer classes.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
Limited hyperparameter exposure via API/CLI.

Missing components:
CLI/API flags for `c_candidates`, `contamination`, `n_estimators`, `random_state`.

Dependencies:
`ModelTrainView`, `cli/cmd/ml_commands.go`.

Recommended next action:
Expose `contamination` and `c_candidates` in API/CLI training options.

### O04 — Algorithm selection

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Classical machine learning

Description:
Selects `logistic_regression` for `Noir-Predict` and `isolation_forest` for `Noir-Detect` (stored in `RegisteredModel.algorithm`), **but** only one algorithm exists per capability (no user-selectable algorithm registry).

Evidence:
- backend/apps/ml_models/predict_pipeline.py:228
- backend/apps/ml_models/detect_pipeline.py:164

Execution flow:
Fixed 1:1 mapping from capability to algorithm.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
Cannot switch between alternative classifiers/detectors (e.g., RandomForest, HistGradientBoosting, OneClassSVM).

Missing components:
Algorithm choice parameter per capability.

Dependencies:
`scikit-learn`.

Recommended next action:
Benchmark alternative sklearn algorithms before adding selector.

### O05 — Hyperparameter configuration

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`NoirPredictTrainer` tunes `C` over `(0.1, 0.5, 1.0, 2.0, 5.0)` using the `validation` split (`predict_pipeline.py:196,227-236`); `NoirDetectTrainer` fixes `n_estimators=60` and accepts `contamination`.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:196,227-236
- backend/apps/ml_models/detect_pipeline.py:139,164

Execution flow:
Sweeps `C` automatically during `Noir-Predict` training and stores chosen `regularization_c` in `training_config`.

Runtime verification:
Passed in `ml_models/tests.py` (`dev.sqlite3` shows `C=1.0` on v1/v2, `C=5.0` on v3).

Limitations:
Fixed `max_iter=1000` and `n_estimators=60`; `contamination` not exposed in CLI.

Missing components:
Configurable hyperparameter search space.

Dependencies:
`NoirPredictTrainer`, `NoirDetectTrainer`.

Recommended next action:
Persist full hyperparameter grid search results in `training_config`.

### O06 — Reproducible random seeds

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
Uses fixed `random_state=42` in `LogisticRegression`, `PlattCalibrator`, `IsolationForest`, and `np.random.default_rng(42)` for zero-variance jitter.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:228
- backend/apps/ml_models/calibration.py:34
- backend/apps/ml_models/detect_pipeline.py:157,169

Execution flow:
Repeated training on the same `LabDatasetVersion` produces identical artifacts and SHA-256 hashes (evidenced by `dormcare-predict v1` & `v2` and `dormcare-detect v1` & `v2` in `dev.sqlite3`).

Runtime verification:
Passed in `ml_models/tests.py` and observed in `dev.sqlite3`.

Limitations:
Seed `42` is hardcoded rather than configurable/stored per run.

Missing components:
Configurable `seed` field on `training_config`.

Dependencies:
`numpy`, `scikit-learn`.

Recommended next action:
Expose optional `random_seed` parameter in `ModelTrainView`.

### O07 — Model evaluation pipeline

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`NoirPredictTrainer` evaluates across `validation`, `calibration`, untouched `test`, and `unseen_variant` splits with 4 baselines; **however**, `NoirDetectTrainer` duplicates `calibration_metrics` into `test_metrics` without evaluating the `test` split separately and omits `precision`/`FNR`.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:240-275
- backend/apps/ml_models/detect_pipeline.py:187-240 (`test_metrics=cal_metrics`)

Execution flow:
Computes binary classification/calibration metrics for `Noir-Predict` and recall/FPR for `Noir-Detect`.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
`NoirDetectTrainer` has no held-out `test` split evaluation.

Missing components:
Separate `test` split evaluation and `precision`/`F1`/`FNR` for `Noir-Detect`.

Dependencies:
`baselines.py`, `detect_pipeline.py`.

Recommended next action:
Fix `detect_pipeline.py:237` to score `test_recs` separately from `cal_recs`.

### O08 — Baseline model comparison

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
`NoirPredictTrainer` benchmarks every trained model against `ConstantProbabilityBaseline`, `HistoricalFrequencyBaseline`, `RuleBasedBaseline`, and `BetaBinomialStatisticalBaseline` on the exact same `test` split.

Evidence:
- backend/apps/ml_models/baselines.py:84-164
- backend/apps/ml_models/predict_pipeline.py:265-275

Execution flow:
Stores all 4 baseline metric objects in `RegisteredModel.baseline_metrics`.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3`.

Limitations:
No baseline comparison is computed for `Noir-Detect` (e.g., comparing `IsolationForest` against univariate MAD z-score alone).

Missing components:
MAD-only statistical baseline comparison for `Noir-Detect`.

Dependencies:
`baselines.py`, `NoirPredictTrainer`.

Recommended next action:
Add univariate MAD baseline metrics alongside `IsolationForest` in `NoirDetectTrainer`.

### O09 — Training metric persistence

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`RegisteredModel` persists `training_config`, `validation_metrics`, `calibration_metrics`, `test_metrics`, `unseen_variant_metrics`, and `baseline_metrics` in JSONFields.

Evidence:
- backend/apps/ml_models/models.py:32-41

Execution flow:
Saved atomically with every trained model.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3`.

Limitations:
Train-split metrics themselves are not explicitly saved (only validation/cal/test/unseen).

Missing components:
Optional `train_metrics` field for train-vs-test generalization gap checks.

Dependencies:
`RegisteredModel`.

Recommended next action:
Record `train_metrics` to detect overfitting.

### O10 — Evaluation metric persistence

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Evaluation metrics (`accuracy`, `precision`, `recall`, `f1`, `roc_auc`, `pr_auc`, `brier_score`, `log_loss`, `ece`, `threshold_score`, `false_positive_rate`, `detection_recall`) persist in `RegisteredModel` and `ModelPromotionEvent.metrics_snapshot`.

Evidence:
- backend/apps/ml_models/models.py:35-41,92
- backend/apps/ml_models/registry.py:67

Execution flow:
Snapshotted into `ModelPromotionEvent` on every lifecycle transition.

Runtime verification:
Passed in `ml_models/tests.py` and verified across 26 `ModelPromotionEvent` rows in `dev.sqlite3`.

Limitations:
None.

Missing components:
None.

Dependencies:
`RegisteredModel`, `ModelPromotionEvent`.

Recommended next action:
Keep immutable snapshots on every transition.

### O11 — Model artifact persistence

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Stores JSON-serialized weights/trees in `RegisteredModel.artifact_json` with `artifact_sha256` verification.

Evidence:
- backend/apps/ml_models/models.py:42-43
- backend/apps/ml_models/artifacts.py:1-85

Execution flow:
Avoids pickle security risks and binds artifact integrity to DB record.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
Stored inline in SQL JSONField.

Missing components:
External object storage option for larger future models.

Dependencies:
Django DB.

Recommended next action:
Keep SHA-256 verification on all artifact reads.

### O12 — Training failure handling

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Raises `NoirPredictTrainingError` / `NoirDetectTrainingError` (mapped to HTTP `400` in `ModelTrainView`) on missing datasets, leakage failures, insufficient data, or single-class targets without saving corrupt models; models failing validation gates persist cleanly as `VALIDATION_FAILED`.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:54-56,198-217
- backend/apps/ml_models/detect_pipeline.py:32-34,75-86
- backend/apps/ml_models/views.py:138-140

Execution flow:
Returns clean JSON errors without leaving partial `RegisteredModel` records on precondition failures.

Runtime verification:
Passed in `ml_models/tests.py` and verified by `VALIDATION_FAILED` rows `#1/#2` in `dev.sqlite3`.

Limitations:
Frontend `ModelRegistryWorkspace.tsx` training button fails with 415 due to missing `Content-Type` header.

Missing components:
Fix `Content-Type` header in `ModelRegistryWorkspace.tsx`.

Dependencies:
`ModelTrainView`.

Recommended next action:
Fix `ModelRegistryWorkspace.tsx` POST headers.

### O13 — Insufficient dataset handling

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
Rejects `<6` training rows or `<2` classes (`NoirPredictTrainer`) and `<4` normal training rows (`NoirDetectTrainer`) with explicit `400` error messages; disables Platt calibration if `<4` cal rows.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:209-217
- backend/apps/ml_models/detect_pipeline.py:84-86
- backend/apps/ml_models/calibration.py:26-32

Execution flow:
Explicit preconditions prevent crashes on tiny `smoke` datasets.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
`NoirDetectTrainer` threshold of `4` normal samples is very small.

Missing components:
Minimum `>= 20` sample floor for `VALIDATED` promotion.

Dependencies:
`NoirPredictTrainer`, `NoirDetectTrainer`.

Recommended next action:
Enforce minimum test/cal sample floors before allowing `VALIDATED` state.

### O14 — Independent validation datasets

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`LabDatasetBuilder` creates disjoint `validation` and `calibration` splits by `sequence_group_id`; `NoirPredictTrainer` tunes `C` on `validation` and `PlattCalibrator` on `calibration`.

Evidence:
- backend/apps/lab/dataset_builder.py:92-118
- backend/apps/ml_models/predict_pipeline.py:203-250

Execution flow:
Prevents overfitting `C` or calibrator params on the test split.

Runtime verification:
Passed in `lab/tests.py` and `ml_models/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`LabDatasetBuilder`.

Recommended next action:
Keep separate `validation` and `calibration` splits.

### O15 — Independent test datasets

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Supporting ML infrastructure

Description:
`NoirPredictTrainer` evaluates on both untouched `test` and `unseen_variant` splits; **however**, `NoirDetectTrainer` reuses `cal_metrics` for `test_metrics` without scoring `test_recs` separately.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:254-275
- backend/apps/ml_models/detect_pipeline.py:236-237

Execution flow:
`Noir-Predict` evaluates held-out `test` and `unseen_variant`; `Noir-Detect` currently skips `test_recs`.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
`Noir-Detect` has no independent `test` split evaluation.

Missing components:
Score `test_recs` separately in `NoirDetectTrainer`.

Dependencies:
`NoirPredictTrainer`, `NoirDetectTrainer`.

Recommended next action:
Fix `NoirDetectTrainer` to evaluate untouched `test` split.

### O16 — Automated model quality gates

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`NoirPredictTrainer` gates `VALIDATED` vs `VALIDATION_FAILED` on test Brier score (`<= constant_brier + 0.02`), and `NoirDetectTrainer` gates on `detection_recall >= 0.5` — **but** the `+0.02` slack on `Noir-Predict` is weak, doesn't enforce beating `rule_based`, and doesn't reject 0-positive test splits.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:294-303
- backend/apps/ml_models/detect_pipeline.py:193-200

Execution flow:
Automatically assigns `VALIDATION_FAILED` if gate fails, preventing `APPROVED`/`ACTIVE` transitions.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3` (`id=1,2` `VALIDATION_FAILED`).

Limitations:
`+0.02` slack permits models worse than constant prevalence; `Noir-Detect` gate ignores FPR ceiling (e.g., FPR <= 0.20).

Missing components:
Stricter multi-metric gates (beat `rule_based` or `constant_prevalence`, min positives, max FPR).

Dependencies:
`NoirPredictTrainer`, `NoirDetectTrainer`.

Recommended next action:
Tighten quality gates in both trainers.

### O17 — Prevention of invalid model deployment

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`ALLOWED_MODEL_TRANSITIONS` (`registry.py:13-24`) forbids `VALIDATION_FAILED` or `QUARANTINED` models from transitioning to `APPROVED`/`SHADOW_DEPLOYED`/`ACTIVE`, verifies SHA-256 before rollout, and `NoirPredictPredictor` blocks unvalidated/quarantined models at inference.

Evidence:
- backend/apps/ml_models/registry.py:13-77
- backend/apps/ml_models/predict_pipeline.py:418-456
- backend/apps/ml_models/tests.py:140-184

Execution flow:
Enforced at both lifecycle transition time and inference time.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
Note: `AnomalyDetector.assess` (`detect_pipeline.py:324`) allows `VALIDATED`/`APPROVED` `Noir-Detect` models to score even before `ACTIVE` promotion if no `ACTIVE` model exists.

Missing components:
Require `ACTIVE`/`SHADOW_DEPLOYED` for `AnomalyDetector.assess` in prod.

Dependencies:
`registry.py`, `predict_pipeline.py`.

Recommended next action:
Tighten `AnomalyDetector.assess` state filter for production environments.

### O18 — CPU-only training support

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
Trains purely on CPU via `scikit-learn` + `numpy` (`LogisticRegression` and `IsolationForest`) with zero GPU/CUDA requirements.

Evidence:
- backend/requirements.txt:12-20
- backend/apps/ml_models/predict_pipeline.py
- backend/apps/ml_models/detect_pipeline.py

Execution flow:
Executes in <1 second on local CPU in tests and `dev.sqlite3`.

Runtime verification:
Passed in `ml_models/tests.py` (`742 ms` in test log).

Limitations:
None.

Missing components:
None.

Dependencies:
`scikit-learn`, `numpy`.

Recommended next action:
Keep lightweight CPU training.

### O19 — CPU-only inference support

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
Pure-NumPy linear dot product + sigmoid + IsolationForest tree-depth scoring runs on CPU with zero GPU dependencies.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:468-505
- backend/apps/ml_models/artifacts.py:42-85

Execution flow:
Runs in sub-millisecond CPU latency inside Django.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`numpy`.

Recommended next action:
Add explicit inference latency telemetry if needed.

### O20 — Training reproducibility

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
Deterministic dataset builder, fixed `random_state=42`, persisted `training_config`, `dataset_version` FK, and `artifact_sha256` ensure exact bitwise reproducibility.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:228
- backend/apps/ml_models/detect_pipeline.py:157,169
- dev.sqlite3 (`dormcare-predict v1` & `v2` share exact `artifact_sha256`: `99fe6ea1...`)

Execution flow:
Re-training on identical dataset produces identical `artifact_sha256`.

Runtime verification:
Verified in `dev.sqlite3` (`RegisteredModel #1` & `#2` have identical metrics and `artifact_sha256`!).

Limitations:
None.

Missing components:
None.

Dependencies:
`RegisteredModel`, `LabDatasetVersion`.

Recommended next action:
Keep deterministic seed & config logging.

### O21 — CLI-accessible model training

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`noir model train --capability Noir-Predict|Noir-Detect --name ... --dataset-id ... --json` triggers `POST /api/project/<id>/ml/models/train/`.

Evidence:
- cli/cmd/ml_commands.go:48-81 (`trainCmd`)
- cli/cmd/intelligence_phases_test.go:33

Execution flow:
Submits training request with 120s HTTP timeout and prints trained model ID, state, and SHA-256.

Runtime verification:
Command registration tested in `make -C cli test`; backend training tested in `ml_models/tests.py`.

Limitations:
Does not expose `--contamination` or `c_candidates`.

Missing components:
Add `--contamination` flag.

Dependencies:
`cli/cmd/ml_commands.go`, `ModelTrainView`.

Recommended next action:
Add `--contamination` flag to `noir model train`.

### O22 — Training job tracking

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
Training runs synchronously inside the HTTP request (`ModelTrainView.post`) without a `TrainingJob` model, job ID, async queue, or progress/cancellation tracking.

Evidence:
- backend/apps/ml_models/views.py:116-143 (`ModelTrainView.post`)
- backend/apps/ml_models/models.py (no `TrainingJob` model)

Execution flow:
Inspected `ml_models/models.py` and `views.py`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Large future datasets could hit HTTP gateway timeouts (e.g., 30s–120s) without async job tracking.

Missing components:
`TrainingJob` model + background worker + `GET /ml/jobs/<id>/`.

Dependencies:
Django / async worker.

Recommended next action:
Introduce async `TrainingJob` tracking if dataset sizes exceed ~10k rows.

### Category P — Model registry and MLOps

### P01 — Central model registry

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`RegisteredModel` (`ml_models/models.py:10-80`) and `ml_models/registry.py` provide a central per-project model registry persisted in SQL.

Evidence:
- backend/apps/ml_models/models.py:10-80 (`RegisteredModel`)
- backend/apps/ml_models/registry.py:1-178

Execution flow:
Tracks `Noir-Predict` and `Noir-Detect` models, states, metrics, artifacts, and promotion events.

Runtime verification:
Passed in `ml_models/tests.py` (`dev.sqlite3` contains 8 `RegisteredModel` rows).

Limitations:
Project-scoped only (no cross-project global/shared base model catalog).

Missing components:
Optional organization/global shared registry tier.

Dependencies:
Django DB.

Recommended next action:
Keep project-scoped registry isolation as default.

### P02 — Model family identification

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`RegisteredModel` indexes `(project, capability, name)` and auto-increments integer `version` per family (`ModelTrainView`).

Evidence:
- backend/apps/ml_models/models.py:27-31 (`capability`, `name`, `version`)
- backend/apps/ml_models/views.py:124-130

Execution flow:
Separates capabilities (`Noir-Predict`, `Noir-Detect`) and named families (`dormcare-predict`, `dormcare-detect`).

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3`.

Limitations:
CLI `noir model list` `--capability` bug (`ml_commands.go:46,79`) hides `Noir-Detect` models unless `--capability` is explicitly passed.

Missing components:
Fix shared `capability` variable in `cli/cmd/ml_commands.go`.

Dependencies:
`RegisteredModel`.

Recommended next action:
Fix `cli/cmd/ml_commands.go` shared `capability` variable.

### P03 — Model versioning

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Enforces unique `(project, capability, name, version)` with immutable `model_uid` UUID and monotonically increasing version numbers (`v1`, `v2`, ...).

Evidence:
- backend/apps/ml_models/models.py:27-31,62-66 (`unique_model_family_version`)

Execution flow:
`version_label` renders `f'{name}:v{version}'`.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3`.

Limitations:
None.

Missing components:
None.

Dependencies:
`RegisteredModel`.

Recommended next action:
Keep immutable version increments.

### P04 — Model metadata

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Persists `model_uid`, `capability`, `name`, `version`, `algorithm`, `lifecycle_state`, `is_champion`, `feature_schema_version`, `training_config`, `created_by`, `approved_by`, timestamps, and `quarantine_reason`.

Evidence:
- backend/apps/ml_models/models.py:27-60

Execution flow:
Returned by `ModelListView` and `ModelDetailView`.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`RegisteredModel`.

Recommended next action:
Include `dataset_version` metadata summary in `ModelListView`.

### P05 — Model artifact storage

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Stores JSON model artifacts (`artifact_json`) and SHA-256 digests (`artifact_sha256`) inside `RegisteredModel`.

Evidence:
- backend/apps/ml_models/models.py:42-43
- backend/apps/ml_models/artifacts.py:11-85

Execution flow:
Serialized/deserialized without `pickle`.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
SQL JSONField storage only.

Missing components:
External blob storage for future non-linear/large models.

Dependencies:
`artifacts.py`.

Recommended next action:
Keep JSON+SHA-256 storage for small sklearn models.

### P06 — Dataset-to-model lineage

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`RegisteredModel.dataset_version` links every trained model to its exact `LabDatasetVersion` (which links to `source_execution_ids` and `checksum_sha256`).

Evidence:
- backend/apps/ml_models/models.py:53 (`dataset_version` FK)
- backend/apps/lab/models.py:48-85

Execution flow:
Recorded at training time and displayed in `ModelDetailView`.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3`.

Limitations:
None.

Missing components:
None.

Dependencies:
`RegisteredModel`, `LabDatasetVersion`.

Recommended next action:
Display dataset lineage version & checksum in `ModelRegistryWorkspace.tsx`.

### P07 — Model training configuration history

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Persists `training_config` JSONField per `RegisteredModel` version (`regularization_c`, `c_candidates`, sample counts, `contamination`).

Evidence:
- backend/apps/ml_models/models.py:34 (`training_config`)

Execution flow:
Inspectable via `GET /ml/models/<id>/` (`noir model inspect`).

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3`.

Limitations:
None.

Missing components:
None.

Dependencies:
`RegisteredModel`.

Recommended next action:
Keep storing full training config.

### P08 — Model performance history

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Stores per-version `baseline_metrics`, `validation_metrics`, `calibration_metrics`, `test_metrics`, and `unseen_variant_metrics`, plus `ModelPromotionEvent.metrics_snapshot` and `ModelDriftReport.performance_metrics`.

Evidence:
- backend/apps/ml_models/models.py:35-41,92,163

Execution flow:
Allows longitudinal comparison across model versions (`v1..v5`).

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3`.

Limitations:
No frontend performance history trend chart across versions.

Missing components:
Version-over-version Brier/recall trend chart in `ModelRegistryWorkspace.tsx`.

Dependencies:
`RegisteredModel`, `ModelDriftReport`.

Recommended next action:
Plot Brier/recall across model versions in `ModelRegistryWorkspace.tsx`.

### P09 — Candidate model registration

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Every training run registers a new `RegisteredModel` (`REGISTERED` -> `VALIDATED`/`VALIDATION_FAILED`) with `ModelPromotionEvent` audit entry.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:292-368
- backend/apps/ml_models/detect_pipeline.py:192-249

Execution flow:
Persists candidate before/regardless of approval.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`RegisteredModel`.

Recommended next action:
Keep registering even failed-validation candidates for auditability.

### P10 — Model validation states

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Enforces 10 states: `REGISTERED`, `VALIDATING`, `VALIDATED`, `VALIDATION_FAILED`, `APPROVED`, `SHADOW_DEPLOYED`, `ACTIVE`, `DEPRECATED`, `QUARANTINED`, `ARCHIVED`.

Evidence:
- backend/apps/ml_models/models.py:11-21 (`LifecycleState`)
- backend/apps/ml_models/registry.py:13-24 (`ALLOWED_MODEL_TRANSITIONS`)

Execution flow:
Transition map strictly constrains valid state transitions.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`registry.py`.

Recommended next action:
Keep strict state machine transitions.

### P11 — Model approval

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`POST /ml/models/<id>/transition/` (`to_state='APPROVED'`) and `noir model approve <id>` transition `VALIDATED -> APPROVED`, recording `approved_by` and `approved_at` after integrity check.

Evidence:
- backend/apps/ml_models/registry.py:37-77
- cli/cmd/ml_commands.go:128 (`noir model approve`)
- frontend/src/components/ModelRegistryWorkspace.tsx:100-115,215

Execution flow:
Requires SHA-256 verification and `VALIDATED` state.

Runtime verification:
Backend/CLI tested in `ml_models/tests.py`; frontend button broken by missing `Content-Type` header (`ModelRegistryWorkspace.tsx:104-107`).

Limitations:
Frontend `Approve` button sends `text/plain` (DRF 415) and has no RBAC differentiation (any project member can approve).

Missing components:
Fix `Content-Type` header in `ModelRegistryWorkspace.tsx` and restrict approval to maintainer/company/admin roles if required.

Dependencies:
`registry.py`, `ModelTransitionView`.

Recommended next action:
Fix `ModelRegistryWorkspace.tsx:104-107` headers.

### P12 — Model rejection

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`VALIDATION_FAILED` models are automatically rejected from promotion, and operators can transition `VALIDATED`/`APPROVED`/`SHADOW_DEPLOYED`/`ACTIVE` models to `QUARANTINED` or `ARCHIVED` (`noir model quarantine`).

Evidence:
- backend/apps/ml_models/registry.py:13-24
- cli/cmd/ml_commands.go:131

Execution flow:
Prevents failed or rejected models from deployment.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3` (`id=1,2` `VALIDATION_FAILED`, `id=4,5` `QUARANTINED`).

Limitations:
No explicit `REJECTED` state distinct from `VALIDATION_FAILED`/`ARCHIVED` for human rejection of a `VALIDATED` candidate.

Missing components:
Optional `REJECTED` label or reason field on `ARCHIVED` transition.

Dependencies:
`registry.py`.

Recommended next action:
Allow attaching rejection reason when archiving a `VALIDATED` candidate.

### P13 — Shadow-mode evaluation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`SHADOW_DEPLOYED` lifecycle state + `ShadowPredictionRecord` + `AdaptivePolicy.Mode.SHADOW` (`AdaptiveDecisionArbiter` logs `NoirPredictPredictor` predictions alongside `CONTINUE` without affecting execution).

Evidence:
- backend/apps/ml_models/models.py:100-148 (`ShadowPredictionRecord`)
- backend/apps/ml_models/adaptive_engine.py:159-160
- cli/cmd/ml_commands.go:129 (`noir model shadow`)

Execution flow:
Predictions are recorded in `ShadowPredictionRecord` (`dev.sqlite3` has 16 rows) and evaluated via `ModelMonitoringView`.

Runtime verification:
Passed in `ml_models/tests.py` (`dev.sqlite3` shows shadow predictions logged).

Limitations:
Frontend `Shadow` button broken by missing `Content-Type` header; `ShadowPredictionRecord.observed_outcome` isn't auto-backfilled after `ModelPredictView` calls (only campaign/manual backfill).

Missing components:
Fix `ModelRegistryWorkspace.tsx` headers and add automatic outcome backfill on `ShadowPredictionRecord`.

Dependencies:
`ShadowPredictionRecord`, `AdaptiveDecisionArbiter`.

Recommended next action:
Auto-populate `ShadowPredictionRecord.observed_outcome` when the next campaign attempt completes.

### P14 — Champion model selection

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
`transition_model_state(..., ACTIVE)` atomically clears `is_champion` on prior champions and promotes the new champion (`is_champion=True`, `lifecycle_state=ACTIVE`) per `(project, capability)`.

Evidence:
- backend/apps/ml_models/registry.py:55-64
- dev.sqlite3 (`id=6` `Noir-Predict` champion, `id=8` `Noir-Detect` champion)

Execution flow:
Uses `select_for_update()` inside `transaction.atomic()` to guarantee at most one active champion per `(project, capability)`.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3`.

Limitations:
No DB unique partial index enforcing single `is_champion=True` per `(project, capability)` (enforced in application transaction code).

Missing components:
Partial unique DB constraint on `(project, capability)` where `is_champion=True`.

Dependencies:
`registry.py`, `RegisteredModel`.

Recommended next action:
Add DB `UniqueConstraint(condition=Q(is_champion=True))` for defense-in-depth.

### P15 — Challenger model evaluation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`compare_champion_vs_challenger` (`POST /ml/models/compare/`, `noir model compare`) evaluates challenger vs active champion (or `constant_prevalence` baseline) on `test_metrics` Brier score and ROC-AUC.

Evidence:
- backend/apps/ml_models/registry.py:80-150 (`compare_champion_vs_challenger`)
- backend/apps/ml_models/views.py:177-188 (`ModelCompareView`)
- cli/cmd/ml_commands.go:134-162

Execution flow:
Computes `challenger_brier`, `champion_brier`, `brier_improvement`, `roc_auc_improvement`, and `recommended_action` (`PROMOTE_CHALLENGER` vs `KEEP_CHAMPION`).

Runtime verification:
Passed in `ml_models/tests.py` (`POST /ml/models/compare/`).

Limitations:
`compare_champion_vs_challenger` is advisory (manual call) and relies on stored `test_metrics` rather than re-scoring challenger & champion on a unified live/held-out dataset when trained on different datasets (`ds-v2` vs `ds-v3`), and has no frontend comparison UI.

Missing components:
Re-score challenger and champion on the *same* reference test split when comparing, and add frontend UI.

Dependencies:
`registry.py`, `ModelCompareView`.

Recommended next action:
Ensure `compare_champion_vs_challenger` verifies matching `dataset_version` or re-evaluates on a shared test set.

### P16 — Model comparison

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Backend `POST /ml/models/compare/` and CLI `noir model compare` work for `Noir-Predict` (Brier/ROC-AUC), **but** lack a frontend comparison UI and `compare_champion_vs_challenger` falls back to `brier_score` (`None` on `Noir-Detect`!) so comparing two `Noir-Detect` models yields `None` improvement.

Evidence:
- backend/apps/ml_models/registry.py:80-150 (checks `brier_score` and `roc_auc`, which are absent in `Noir-Detect` `test_metrics`)
- frontend/src/components/ModelRegistryWorkspace.tsx (no compare button or view)

Execution flow:
Compares `brier_score` / `roc_auc` stored in `test_metrics`.

Runtime verification:
Passed in `ml_models/tests.py` (for `Noir-Predict`).

Limitations:
Does not support `Noir-Detect` recall/FPR comparison cleanly and has no frontend UI.

Missing components:
`Noir-Detect` recall/FPR comparison branch in `registry.py` and UI comparison modal.

Dependencies:
`compare_champion_vs_challenger`.

Recommended next action:
Add `Noir-Detect` comparison logic (`detection_recall` / `false_positive_rate`) and frontend comparison table.

### P17 — Model promotion

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`transition_model_state` promotes `VALIDATED -> APPROVED -> SHADOW_DEPLOYED -> ACTIVE` with SHA-256 verification and `ModelPromotionEvent` logging.

Evidence:
- backend/apps/ml_models/registry.py:37-77
- cli/cmd/ml_commands.go:128-132 (`approve`, `shadow`, `deploy`)

Execution flow:
Supports CLI, REST API, and (once `Content-Type` fixed) frontend.

Runtime verification:
Passed in `ml_models/tests.py` and verified across 26 `ModelPromotionEvent` rows in `dev.sqlite3`.

Limitations:
Frontend `ModelRegistryWorkspace.tsx:104-107` `transitionModel` omits `Content-Type: application/json` (returns HTTP 415).

Missing components:
Fix `Content-Type` header in `ModelRegistryWorkspace.tsx`.

Dependencies:
`registry.py`, `ModelTransitionView`.

Recommended next action:
Fix `ModelRegistryWorkspace.tsx` `Content-Type` header.

### P18 — Model deployment

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Promoting a model to `ACTIVE` marks `is_champion=True` and `deployed_at`, making it immediately active for `NoirPredictPredictor`, `AnomalyDetector`, `ModelPredictView`, and `TestingCampaign`s.

Evidence:
- backend/apps/ml_models/registry.py:55-68
- backend/apps/ml_models/predict_pipeline.py:390-414
- backend/apps/ml_models/detect_pipeline.py:322-335

Execution flow:
Live Django inference endpoints query the active champion dynamically from SQL.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3` (`id=6` & `id=8` deployed as `ACTIVE`).

Limitations:
`DeterministicExecutionController` (`noir regression --ai-loop`) still ignores deployed models in `RegisteredModel`.

Missing components:
Connect `DeterministicExecutionController` to deployed `RegisteredModel` champions.

Dependencies:
`RegisteredModel`, `NoirPredictPredictor`, `AnomalyDetector`.

Recommended next action:
Wire deployed `ACTIVE` champions into `intelligence.controller`.

### P19 — Model deactivation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Promoting a new champion automatically moves the prior champion to `DEPRECATED` (`is_champion=False`); models can also be transitioned to `ARCHIVED` or `QUARANTINED`.

Evidence:
- backend/apps/ml_models/registry.py:13-24,55-64

Execution flow:
Updates `is_champion=False` and logs `ModelPromotionEvent`.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3` (`id=3,7` `DEPRECATED`).

Limitations:
No standalone `noir model deactivate` command (must use `quarantine` or deploy replacement/rollback).

Missing components:
Optional `ARCHIVED` transition button in UI/CLI.

Dependencies:
`registry.py`.

Recommended next action:
Add `archive` action in CLI/UI if needed.

### P20 — Model quarantine

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Quarantines degraded/bad models (`ACTIVE`/`SHADOW_DEPLOYED`/`DEPRECATED`/`APPROVED`/`VALIDATED` -> `QUARANTINED`), clears `is_champion`, sets `quarantine_reason`, blocks inference and rollback, and supports auto-quarantine on critical drift.

Evidence:
- backend/apps/ml_models/registry.py:13-24,60-72,175-176
- backend/apps/ml_models/monitoring.py:69-79
- cli/cmd/ml_commands.go:131 (`noir model quarantine`)

Execution flow:
`QUARANTINED` models can never be re-deployed (`ALLOWED_MODEL_TRANSITIONS['QUARANTINED'] = {'ARCHIVED'}`).

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3` (`id=4,5` `QUARANTINED`).

Limitations:
Frontend `Quarantine` button broken by missing `Content-Type` header in `ModelRegistryWorkspace.tsx`.

Missing components:
Fix `Content-Type` header in `ModelRegistryWorkspace.tsx`.

Dependencies:
`registry.py`, `monitoring.py`.

Recommended next action:
Fix `ModelRegistryWorkspace.tsx` header.

### P21 — Model rollback

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`rollback_to_version()` (`POST /ml/models/rollback/`, `noir model rollback`) restores the previous healthy non-quarantined (`DEPRECATED`/`APPROVED`/`SHADOW_DEPLOYED`) version with integrity verification to `ACTIVE` champion.

Evidence:
- backend/apps/ml_models/registry.py:153-178 (`rollback_to_version`)
- backend/apps/ml_models/views.py:190-205 (`ModelRollbackView`)
- cli/cmd/ml_commands.go:164-193

Execution flow:
Atomically swaps champion back to target version (or latest non-quarantined prior version) and logs `ModelPromotionEvent`.

Runtime verification:
Passed in `ml_models/tests.py` (`test_rollback_restores_previous_non_quarantined_champion`).

Limitations:
No frontend `Rollback` button in `ModelRegistryWorkspace.tsx`.

Missing components:
Rollback button in `ModelRegistryWorkspace.tsx`.

Dependencies:
`registry.py`, `ModelRollbackView`.

Recommended next action:
Add Rollback action button in `ModelRegistryWorkspace.tsx`.

### P22 — Model lifecycle audit trail

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`ModelPromotionEvent` persists immutable transition logs (`from_state`, `to_state`, `reason`, `metrics_snapshot`, `actor`, `created_at`), inspectable via `GET /ml/models/<id>/` and `noir model inspect`.

Evidence:
- backend/apps/ml_models/models.py:83-97 (`ModelPromotionEvent`)
- backend/apps/ml_models/registry.py:66-73
- backend/apps/ml_models/views.py:145-161

Execution flow:
Every state change creates a `ModelPromotionEvent` inside the same atomic transaction.

Runtime verification:
Passed in `ml_models/tests.py` (`dev.sqlite3` contains 26 `ModelPromotionEvent` rows).

Limitations:
Not displayed in `ModelRegistryWorkspace.tsx`.

Missing components:
Lifecycle timeline drawer in `ModelRegistryWorkspace.tsx`.

Dependencies:
`ModelPromotionEvent`.

Recommended next action:
Render `events` audit trail in `ModelRegistryWorkspace.tsx`.

### P23 — Model deployment history

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Tracked via `RegisteredModel.deployed_at`, `ModelPromotionEvent` transitions to `ACTIVE`/`SHADOW_DEPLOYED`/`DEPRECATED`, and `TestingCampaign.pinned_model`.

Evidence:
- backend/apps/ml_models/models.py:45,83-97

Execution flow:
Full deployment and deprecation history preserved per model.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3`.

Limitations:
None.

Missing components:
None.

Dependencies:
`ModelPromotionEvent`.

Recommended next action:
Surface deployment history in UI.

### P24 — Rejection of models that fail validation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Models failing training quality gates enter `VALIDATION_FAILED` and `ALLOWED_MODEL_TRANSITIONS['VALIDATION_FAILED'] = {'ARCHIVED'}` blocks approval, shadow, and active deployment.

Evidence:
- backend/apps/ml_models/registry.py:17
- backend/apps/ml_models/predict_pipeline.py:294-303
- backend/apps/ml_models/detect_pipeline.py:193-200

Execution flow:
Any `transition_model_state` call attempting `APPROVED`/`ACTIVE` raises `ModelLifecycleError` (HTTP `400`).

Runtime verification:
Passed in `ml_models/tests.py` (`test_validation_failed_model_cannot_promote`) and verified in `dev.sqlite3` (`id=1,2`).

Limitations:
None in enforcement; initial gate tolerances themselves could be stricter (`O16`/`D25`).

Missing components:
Stricter quality gate criteria.

Dependencies:
`registry.py`.

Recommended next action:
Keep strict transition guard.

### P25 — Atomic model promotion

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`transition_model_state` and `rollback_to_version` wrap champion swap, state update, and event logging in `@transaction.atomic` with `select_for_update()`.

Evidence:
- backend/apps/ml_models/registry.py:35-77,153-178

Execution flow:
Prevents split-brain dual champions under concurrent promotion requests.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
SQLite serializes writes via file locks; full row-lock concurrency requires Postgres in production.

Missing components:
None.

Dependencies:
Django `transaction.atomic`, `select_for_update`.

Recommended next action:
Keep atomic locking and add DB partial unique index for defense-in-depth.

### P26 — Model artifact integrity verification

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`verify_artifact_integrity(artifact_json, artifact_sha256)` computes canonical JSON SHA-256 and blocks `APPROVED`/`SHADOW_DEPLOYED`/`ACTIVE` transitions and `NoirPredictPredictor` inference if tampered.

Evidence:
- backend/apps/ml_models/artifacts.py:11-20
- backend/apps/ml_models/registry.py:46-48
- backend/apps/ml_models/predict_pipeline.py:447-456
- backend/apps/ml_models/tests.py:155-184

Execution flow:
Verified both at promotion and inference time for `Noir-Predict`.

Runtime verification:
Passed in `ml_models/tests.py` (`test_artifact_integrity_rejects_tampering`).

Limitations:
`AnomalyDetector.assess` (`detect_pipeline.py:322-375`) does NOT call `verify_artifact_integrity` before scoring `IsolationForest` JSON (only `registry.py` checks it on promotion).

Missing components:
Call `verify_artifact_integrity` inside `AnomalyDetector.assess` before `score_isolation_forest_json`.

Dependencies:
`artifacts.py`, `detect_pipeline.py`.

Recommended next action:
Add `verify_artifact_integrity` check in `AnomalyDetector.assess`.

### P27 — Safe concurrent deployment behavior

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`select_for_update()` in `registry.py` serializes simultaneous champion updates, and `TestingCampaign.pinned_model` freezes a model reference per campaign — **but** in-flight inference calls without `pinned_model` read the latest `ACTIVE` model dynamically, and SQLite lacks true row-level locking.

Evidence:
- backend/apps/ml_models/registry.py:40-44
- backend/apps/campaigns/models.py:56 (`pinned_model`)

Execution flow:
Atomic DB swap prevents partial writes; `pinned_model` keeps campaign consistency when set.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
`CampaignCreateSerializer` doesn't expose `pinned_model`, and `AnomalyDetector` doesn't lock/pin a `Noir-Detect` model per campaign.

Missing components:
Expose `pinned_model_id` in `CampaignCreateSerializer` and run production DB on Postgres.

Dependencies:
Django `select_for_update`, Postgres.

Recommended next action:
Expose `pinned_model_id` in `CampaignCreateSerializer`.

### P28 — Project-level model isolation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
All `RegisteredModel`, `AdaptivePolicy`, `ShadowPredictionRecord`, `ModelDriftReport`, and `AnomalyEvent` records are scoped by `project` FK, protected by `ProjectScopedView`, and double-checked in `NoirPredictPredictor.predict`.

Evidence:
- backend/apps/ml_models/views.py:9-15 (`ProjectScopedView`)
- backend/apps/ml_models/predict_pipeline.py:415-416
- backend/apps/ml_models/tests.py:367-370

Execution flow:
Unauthorized users get HTTP `403`; cross-project model IDs get `404` or `NoirPredictTrainingError`.

Runtime verification:
Passed in `ml_models/tests.py` (`GET /api/project/1/ml/models/ 403`).

Limitations:
None.

Missing components:
None.

Dependencies:
`ProjectScopedView`, `get_project_with_permission`.

Recommended next action:
Maintain strict project-level scoping.

### P29 — Model registry CLI commands

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Implements `noir model train|list|inspect|approve|shadow|deploy|monitor|compare|quarantine|rollback`, **but** `noir model list` has a variable-aliasing bug defaulting `--capability` to `Noir-Predict` (hiding `Noir-Detect`), and `list`/`inspect` ignore `--json`.

Evidence:
- cli/cmd/ml_commands.go:17-222
- cli/cmd/intelligence_phases_test.go:29-39

Execution flow:
Maps directly to `/api/project/<id>/ml/models/...` endpoints.

Runtime verification:
Registration of `train`, `compare`, `deploy`, `rollback`, `monitor` verified in `make -C cli test`.

Limitations:
`noir model list` filters out `Noir-Detect` by default due to shared `capability` variable (`L23,46,79,192`); `list`/`inspect`/`approve`/`shadow`/`quarantine` lack unit tests in `intelligence_phases_test.go`.

Missing components:
Fix shared `capability` var and add unit tests for all `noir model` subcommands.

Dependencies:
`cli/cmd/ml_commands.go`.

Recommended next action:
Fix shared `capability` variable in `cli/cmd/ml_commands.go` immediately.

### P30 — Model registry backend API

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Exposes 8 endpoints under `/api/project/<id>/ml/models/`: ``, `train/`, `compare/`, `rollback/`, `predict/`, `<id>/`, `<id>/transition/`, `<id>/monitor/`.

Evidence:
- backend/apps/ml_models/urls.py:19-28
- backend/apps/ml_models/views.py:96-269

Execution flow:
All endpoints authenticated and project-RBAC scoped.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`apps.ml_models.views`.

Recommended next action:
Add OpenAPI/schema documentation for all `/ml/` endpoints.

### P31 — Model registry frontend interface

Implementation status: BROKEN
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Conventional software automation

Description:
`ModelRegistryWorkspace.tsx` fetches and displays registered models, `test_metrics.brier_score`, `roc_auc`, `detection_recall`, `AdaptivePolicy`s, and `AdaptiveSimulationResult`s, **but** ALL `POST` action buttons (`Train`, `Approve`, `Shadow`, `Deploy`, `Quarantine`, `Run Simulation`) omit `'Content-Type': 'application/json'` (causing DRF HTTP `415`), and it lacks `Monitor`, `Compare`, `Rollback`, `Lifecycle Events`, and `Drift Reports` views.

Evidence:
- frontend/src/components/ModelRegistryWorkspace.tsx:1-290
- frontend/src/pages/ProjectAnalyticsPage.tsx:149
- frontend/src/utils/api.ts:106-117

Execution flow:
GETs load registry state; all 3 POST handlers (`L80, L104, L127`) fail in browser without `Content-Type: application/json`.

Runtime verification:
TypeScript lint passed; broken POST headers confirmed via static inspection of `ModelRegistryWorkspace.tsx` + `api.ts`.

Limitations:
All mutating buttons fail with 415 in browser; missing monitoring, compare, rollback, and audit trail UI.

Missing components:
Add `'Content-Type': 'application/json'` + `checkAndRefreshToken()`, and add Monitor/Compare/Rollback/Drift panels.

Dependencies:
`ModelRegistryWorkspace.tsx`, `apiFetch`.

Recommended next action:
Fix `Content-Type: application/json` in `ModelRegistryWorkspace.tsx`.

### Category Q — Model monitoring and continuous learning

### Q01 — Runtime model inference monitoring

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Statistical prediction

Description:
`evaluate_model_monitoring()` (`POST /ml/models/<id>/monitor/`, `noir model monitor <id>`) monitors up to 500 `ShadowPredictionRecord`s for distribution drift and live calibration, **but** it is manually triggered (not continuous/automatic at runtime), and `Noir-Detect` has no shadow prediction monitoring.

Evidence:
- backend/apps/ml_models/monitoring.py:11-97 (`evaluate_model_monitoring`)
- backend/apps/ml_models/views.py:249-269 (`ModelMonitoringView`)
- cli/cmd/ml_commands.go:195-221

Execution flow:
Queries `ShadowPredictionRecord(model=model, status='AVAILABLE')` and creates a `ModelDriftReport`.

Runtime verification:
Passed in `ml_models/tests.py` (`[Phase 12 Monitoring] max_psi=7.681055 alert=critical`) and `dev.sqlite3` (`4` drift reports).

Limitations:
Only runs on demand via API/CLI; `Noir-Detect` does not emit `ShadowPredictionRecord`s so monitoring for `Noir-Detect` always sees `sample_count=0` (`dev.sqlite3` `ModelDriftReport #1`).

Missing components:
Automatic periodic/post-campaign monitoring trigger and `Noir-Detect` score-drift tracking.

Dependencies:
`ShadowPredictionRecord`, `ModelDriftReport`.

Recommended next action:
Trigger `evaluate_model_monitoring` automatically at `TestingCampaign` completion.

### Q02 — Model input distribution monitoring

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Statistical prediction

Description:
Compares live `ShadowPredictionRecord.feature_vector` distributions against `artifact_json['train_reference_stats']['numeric_quantiles']`.

Evidence:
- backend/apps/ml_models/monitoring.py:24-56
- backend/apps/ml_models/predict_pipeline.py:277-285 (`train_reference_stats`)

Execution flow:
Extracts live numeric feature arrays from recent shadow records and computes PSI & KS tests per feature.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3` (`ModelDriftReport #4`).

Limitations:
Only monitors numeric features (categorical drift for `fault_type`/`workload_profile` is not monitored); requires `>= 4` shadow samples.

Missing components:
Categorical distribution shift checks (chi-square / TVD).

Dependencies:
`ShadowPredictionRecord`, `drift.py`.

Recommended next action:
Add categorical distribution monitoring for `fault_type` and `workload_profile`.

### Q03 — Data drift detection

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Statistical prediction

Description:
Implements Population Stability Index (`compute_psi`, 8 quantile bins) and two-sample Kolmogorov-Smirnov test (`compute_ks_test`) in `ml_models/drift.py`.

Evidence:
- backend/apps/ml_models/drift.py:1-47 (`compute_psi`, `compute_ks_test`)
- backend/apps/ml_models/monitoring.py:30-56

Execution flow:
Detects distribution shifts when `max_psi >= 0.20` (`warning`) or `>= 0.35` (`critical`).

Runtime verification:
Passed in `ml_models/tests.py` (`max_psi=7.681055`) and `dev.sqlite3` (`ModelDriftReport #4`: `max_psi=7.877285`, `drift_detected=1`).

Limitations:
Note: `train_reference_stats` stores only 9 quantile values (`0, 12.5, ..., 100`), so `compute_ks_test` compares live samples against those 9 summary quantiles rather than the full empirical training sample (or stored sample).

Missing components:
Store a deterministic stratified subsample (e.g., 200 training values) for exact two-sample KS power.

Dependencies:
`drift.py`, `numpy`.

Recommended next action:
Store larger quantile/empirical reference sample (`~100` points) for more accurate KS p-values.

### Q04 — Feature drift detection

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Statistical prediction

Description:
Computes per-feature PSI (`feature_psi_scores`) and KS p-values (`feature_ks_pvalues`) across all numeric features present in `train_reference_stats`.

Evidence:
- backend/apps/ml_models/monitoring.py:31-56
- dev.sqlite3 `ml_models_modeldriftreport` row #4 (17 features scored)

Execution flow:
Persists per-feature PSI and KS scores in `ModelDriftReport`.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3`.

Limitations:
Excludes missingness indicators and categorical features.

Missing components:
Categorical feature drift tracking.

Dependencies:
`drift.py`, `monitoring.py`.

Recommended next action:
Display top drifted features in frontend.

### Q05 — Prediction drift detection

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`evaluate_model_monitoring()` checks feature PSI (`feature_psi_scores`) and live labeled Brier (`performance_metrics`), **but** never computes PSI/KS/shift on the model's predicted probabilities (`calibrated_probability`) themselves.

Evidence:
- backend/apps/ml_models/monitoring.py:11-97 (no check on `[s.calibrated_probability for s in shadows]`)

Execution flow:
Inspected `monitoring.py` and `ModelDriftReport` model; no `prediction_drift` field exists.

Runtime verification:
Confirmed by static inspection.

Limitations:
Unlabeled prediction shifts (output probability collapse or skew) are not directly flagged if features shift subtly.

Missing components:
Compute PSI/KS between calibration predicted probabilities and live `ShadowPredictionRecord.calibrated_probability`.

Dependencies:
`monitoring.py`, `ShadowPredictionRecord`.

Recommended next action:
Add `prediction_psi` and mean-prediction shift to `ModelDriftReport`.

### Q06 — Model performance degradation detection

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Statistical prediction

Description:
Computes `performance_metrics` (`compute_binary_classification_metrics`) on labeled `ShadowPredictionRecord`s (`observed_outcome in (0, 1)`) and flags `severe_perf_drop` when `len >= 10` and `live_brier > base_brier + 0.15`, **but** requires manual/external population of `ShadowPredictionRecord.observed_outcome`.

Evidence:
- backend/apps/ml_models/monitoring.py:57-68

Execution flow:
Compares live labeled Brier score against model's `test_metrics['brier_score']`.

Runtime verification:
Passed in `ml_models/tests.py` (`ModelDriftReport #4` in `dev.sqlite3` evaluated 12 labeled shadows).

Limitations:
`ShadowPredictionRecord.observed_outcome` is not automatically populated when `NoirPredictPredictor` runs during `TestingCampaign` (`coordinator.py` calls `decide` for the *current* completed attempt, not backfilling the *prior* attempt's `ShadowPredictionRecord`!).

Missing components:
Automatic `observed_outcome` backfill on `ShadowPredictionRecord` in `coordinator.py` when the next attempt finishes.

Dependencies:
`monitoring.py`, `coordinator.py`, `ShadowPredictionRecord`.

Recommended next action:
Backfill prior attempt's `ShadowPredictionRecord.observed_outcome` inside `CampaignOrchestrator.submit_attempt_result`.

### Q07 — Calibration degradation detection

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Statistical prediction

Description:
`performance_metrics` inside `ModelDriftReport` computes live `ece` and `brier_score` on labeled shadows, **but** drift/quarantine thresholds only inspect `live_brier > base_brier + 0.15` (ignoring `ece` degradation directly).

Evidence:
- backend/apps/ml_models/monitoring.py:57-68

Execution flow:
`compute_binary_classification_metrics` returns `ece`, persisted in `ModelDriftReport.performance_metrics`.

Runtime verification:
Verified in `dev.sqlite3` (`ModelDriftReport #4`: `ece=0.009539`).

Limitations:
No explicit `ece` threshold check or `calibration_delta` alert rule.

Missing components:
Explicit `ece` degradation threshold (`live_ece - base_ece > threshold`).

Dependencies:
`monitoring.py`, `baselines.py`.

Recommended next action:
Add `ece` delta alert rule in `monitoring.py`.

### Q08 — Configurable monitoring thresholds

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
Thresholds `max_psi >= 0.20` (warning), `max_psi >= 0.35` (critical), `len >= 10`, and `live_brier > base_brier + 0.15` are hardcoded constants in `monitoring.py:60-68`.

Evidence:
- backend/apps/ml_models/monitoring.py:60-68

Execution flow:
Inspected `evaluate_model_monitoring()` and `ModelMonitoringView`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Operators cannot tune drift sensitivity per project.

Missing components:
Project/policy-level `psi_warning_threshold`, `psi_critical_threshold`, and `brier_degradation_threshold`.

Dependencies:
`monitoring.py`, `AdaptivePolicy`.

Recommended next action:
Move monitoring thresholds onto `AdaptivePolicy` or project monitoring settings.

### Q09 — Drift report generation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Statistical prediction

Description:
`evaluate_model_monitoring()` generates and persists `ModelDriftReport` (`sample_count`, `feature_psi_scores`, `feature_ks_pvalues`, `max_psi`, `drift_detected`, `performance_metrics`, `alert_level`, `recommendation`).

Evidence:
- backend/apps/ml_models/models.py:151-172 (`ModelDriftReport`)
- backend/apps/ml_models/monitoring.py:11-97

Execution flow:
Triggered via `POST /ml/models/<id>/monitor/` or `noir model monitor <id>`.

Runtime verification:
Passed in `ml_models/tests.py` and verified in `dev.sqlite3` (4 `ModelDriftReport` rows).

Limitations:
Generated on demand only; `sample_count=0` returns `drift_detected=False` (`alert_level='none'`) cleanly.

Missing components:
Automatic drift report generation after campaigns.

Dependencies:
`ModelDriftReport`.

Recommended next action:
Trigger monitoring automatically after campaigns complete.

### Q10 — Historical monitoring reports

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`ModelDriftReport` records are stored historically and returned in `GET /ml/models/` (`latest_drift`) and `GET /ml/models/<id>/` (`drift_reports[:10]`).

Evidence:
- backend/apps/ml_models/models.py:151-172
- backend/apps/ml_models/views.py:107,158

Execution flow:
Queryable per model in API and `noir model inspect`.

Runtime verification:
Passed in `ml_models/tests.py` (`dev.sqlite3` has 4 historical reports).

Limitations:
Not displayed in frontend `ModelRegistryWorkspace.tsx`.

Missing components:
Drift report history table/chart in `ModelRegistryWorkspace.tsx`.

Dependencies:
`ModelDriftReport`.

Recommended next action:
Render `drift_reports` in `ModelRegistryWorkspace.tsx`.

### Q11 — Monitoring CLI commands

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`noir model monitor <model-id> [--auto-quarantine] [--json]` calls `POST /ml/models/<id>/monitor/`.

Evidence:
- cli/cmd/ml_commands.go:195-221 (`monitorCmd`)
- cli/cmd/intelligence_phases_test.go:35

Execution flow:
Prints summary (`report_id`, `samples`, `max_psi`, `alert`, `state`, `recommendation`) or JSON.

Runtime verification:
Registration tested in `make -C cli test`; backend endpoint tested in `ml_models/tests.py`.

Limitations:
No `noir model drift-history` command.

Missing components:
Optional `--list` / drift history view.

Dependencies:
`cli/cmd/ml_commands.go`.

Recommended next action:
Keep `noir model monitor` covered by CLI unit tests.

### Q12 — Monitoring API

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`POST /api/project/<id>/ml/models/<model_id>/monitor/` runs monitoring, and `GET /api/project/<id>/ml/models/<model_id>/` returns `drift_reports`.

Evidence:
- backend/apps/ml_models/urls.py:26-27
- backend/apps/ml_models/views.py:145-161,249-269

Execution flow:
Accepts `auto_quarantine` boolean and returns drift report JSON.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`ModelMonitoringView`, `ModelDetailView`.

Recommended next action:
Keep API contract stable.

### Q13 — Monitoring dashboard

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`ModelRegistryWorkspace.tsx` does NOT fetch or render `latest_drift`, `drift_reports`, PSI/KS charts, or trigger `POST .../monitor/`.

Evidence:
- frontend/src/components/ModelRegistryWorkspace.tsx:1-290 (zero references to `monitor` or `drift`)

Execution flow:
Inspected `ModelRegistryWorkspace.tsx` and all frontend pages.

Runtime verification:
Confirmed by static inspection.

Limitations:
Operators cannot view drift reports or run monitoring from the web UI.

Missing components:
Drift monitoring tab/panel in `ModelRegistryWorkspace.tsx`.

Dependencies:
`ModelRegistryWorkspace.tsx`, `Recharts`.

Recommended next action:
Add PSI/KS drift visualization and `Run Drift Check` button to `ModelRegistryWorkspace.tsx`.

### Q14 — Drift alert generation

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Statistical prediction

Description:
`ModelDriftReport` sets `alert_level` (`'none'`, `'warning'`, `'critical'`) and `recommendation`, **but** does NOT create `accounts.Notification` alerts, `AnomalyEvent`s, or push WebSocket/email alerts.

Evidence:
- backend/apps/ml_models/monitoring.py:60-68,87-96
- backend/apps/accounts/models.py (`Notification` not called by `monitoring.py`)

Execution flow:
Persists `alert_level` on `ModelDriftReport` only.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
Users are not proactively notified when critical drift occurs.

Missing components:
Emit `accounts.Notification` (or webhook/WS alert) when `alert_level == 'critical'`.

Dependencies:
`monitoring.py`, `accounts.Notification`.

Recommended next action:
Create a project-owner `Notification` on critical model drift.

### Q15 — Automatic model quarantine after degradation

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`evaluate_model_monitoring(..., auto_quarantine_on_severe_degradation=True)` automatically transitions `ACTIVE`/`SHADOW_DEPLOYED` models to `QUARANTINED` when `alert_level == 'critical'`, **but** `ModelMonitoringView` defaults `auto_quarantine` to `False` and monitoring itself is not scheduled automatically (`dev.sqlite3` Model #6 stayed `ACTIVE` despite critical drift!).

Evidence:
- backend/apps/ml_models/monitoring.py:69-79
- backend/apps/ml_models/views.py:252 (`bool(request.data.get('auto_quarantine', False))`)
- dev.sqlite3 (`ModelDriftReport #4` critical drift while `RegisteredModel #6` remained `ACTIVE`)

Execution flow:
Requires caller to invoke `/monitor/` with `auto_quarantine=True`.

Runtime verification:
Auto-quarantine code tested in `ml_models/tests.py`; opt-in default confirmed in `views.py:252` and `dev.sqlite3`.

Limitations:
Because `auto_quarantine` defaults to `False` and monitoring is manual, a critically drifted champion can stay `ACTIVE` indefinitely.

Missing components:
Automatic post-campaign drift check with configurable auto-quarantine policy.

Dependencies:
`monitoring.py`, `registry.py`.

Recommended next action:
Default `auto_quarantine=True` on `critical` degradation or enforce drift check inside `AdaptiveDecisionArbiter`.

### Q16 — Safe fallback after model degradation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Once quarantined (or expired/unvalidated), `NoirPredictPredictor` refuses inference (`MODEL_UNAVAILABLE` / `MODEL_UNVALIDATED`) and `AdaptiveDecisionArbiter` automatically falls back to deterministic `CONTINUE` (or `STATISTICAL_ADAPTIVE` if configured).

Evidence:
- backend/apps/ml_models/predict_pipeline.py:418-433
- backend/apps/ml_models/adaptive_engine.py:139-148

Execution flow:
Quarantine immediately disables ML early stopping and reverts to safe deterministic behavior.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
None once quarantined.

Missing components:
Automatic quarantine trigger (see `Q15`).

Dependencies:
`NoirPredictPredictor`, `AdaptiveDecisionArbiter`.

Recommended next action:
Combine with automatic post-campaign drift checks.

### Q17 — Automatic rollback policy

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`monitoring.py` only supports auto-quarantine (falling back to deterministic policy); it never automatically triggers `rollback_to_version()` to restore an earlier champion.

Evidence:
- backend/apps/ml_models/monitoring.py:69-85
- backend/apps/ml_models/registry.py:153-178 (`rollback_to_version` called only by `ModelRollbackView`)

Execution flow:
Inspected `monitoring.py` and `registry.py`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Rollback always requires manual operator action.

Missing components:
Optional `auto_rollback_on_quarantine` policy setting (preferring safe deterministic fallback by default).

Dependencies:
`monitoring.py`, `rollback_to_version`.

Recommended next action:
Keep deterministic fallback as primary safe response; add optional operator-approved rollback recommendation.

### Q18 — Scheduled retraining

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No cron, Celery, Django management command, or background scheduler triggers periodic model retraining.

Evidence:
- backend/apps/ml_models/
- backend/apps/projects/management/ (empty `commands/` check — no ML retraining commands)

Execution flow:
Inspected entire `backend/` directory; no scheduled tasks or workers exist.

Runtime verification:
Confirmed by static inspection.

Limitations:
Retraining is 100% manual (`POST /ml/models/train/` or `noir model train`).

Missing components:
Background task scheduler (Celery/Django-Q/cron) + retraining management command.

Dependencies:
`ModelTrainView`.

Recommended next action:
Add a Django management command `train_project_models` and schedule worker.

### Q19 — Drift-triggered retraining

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
Detecting `drift_detected=True` in `monitoring.py` only logs a recommendation string and optionally quarantines; it never triggers dataset rebuild or retraining.

Evidence:
- backend/apps/ml_models/monitoring.py:69-96

Execution flow:
Inspected `monitoring.py`.

Runtime verification:
Confirmed by static inspection.

Limitations:
No closed-loop drift-to-retrain pipeline.

Missing components:
Optional candidate-retraining hook (registering a `VALIDATED` challenger for human approval, never auto-activating).

Dependencies:
`monitoring.py`, `NoirPredictTrainer`.

Recommended next action:
On critical drift, enqueue candidate challenger training awaiting human approval.

### Q20 — Continuous learning from newly completed experiments

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
Completed `TestingCampaign`s and `FaultInjection`s write `ExecutionTelemetrySummary` / `TestRun` rows, **but** nothing automatically appends them to a trainable dataset, retrains models, or updates weights.

Evidence:
- backend/apps/campaigns/coordinator.py
- backend/apps/ml_models/

Execution flow:
Inspected `campaigns/` and `ml_models/`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Models remain static snapshots of `LabDatasetVersion` until manually retrained on Lab data.

Missing components:
Real-run dataset builder + gated candidate retraining pipeline.

Dependencies:
`apps.telemetry`, `apps.ml_models`.

Recommended next action:
Build real-run dataset refresh pipeline feeding candidate challenger training.

### Q21 — Human feedback incorporation

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Conventional software automation

Description:
`AnomalyEventActionView` persists human `acknowledge`/`resolve`/`dismiss` actions (`models.py:300-354`), **but** dismissed/resolved anomaly labels are never fed back into `NoirDetectTrainer`, `Noir-Predict`, or `RootCauseIndicator`.

Evidence:
- backend/apps/ml_models/views.py:441-456 (`AnomalyEventActionView`)
- backend/apps/ml_models/detect_pipeline.py (never queries `AnomalyEvent.status == 'DISMISSED'`)

Execution flow:
Operators can mark anomalies dismissed/resolved, yet trainers ignore those labels.

Runtime verification:
Action endpoint tested in `ml_models/tests.py`.

Limitations:
Human feedback is write-only audit metadata, not a learning signal.

Missing components:
Incorporate `DISMISSED` false-positive and confirmed `RESOLVED` anomaly events into `NoirDetectTrainer` calibration/retraining.

Dependencies:
`AnomalyEvent`, `NoirDetectTrainer`.

Recommended next action:
Use `AnomalyEvent` `DISMISSED` / confirmed labels in `Noir-Detect` threshold recalibration.

### Q22 — Dataset refresh pipeline

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No automated job refreshes `LabDatasetVersion` or `TelemetryDatasetExport` when new runs complete.

Evidence:
- backend/apps/lab/dataset_builder.py
- backend/apps/telemetry/dataset_export.py

Execution flow:
Both dataset builders run strictly on explicit user POST requests.

Runtime verification:
Confirmed by static inspection.

Limitations:
Datasets become stale as new experiments execute.

Missing components:
Incremental or scheduled dataset refresh pipeline.

Dependencies:
`LabDatasetBuilder`, `TelemetryDatasetExporter`.

Recommended next action:
Add incremental dataset build trigger for newly completed experiments.

### Q23 — Retraining validation gates

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Manual re-training runs pass through the same initial `VALIDATED` gate (`predict_pipeline.py:294-303`, `detect_pipeline.py:193-200`) and lifecycle approval state machine (`APPROVED -> SHADOW_DEPLOYED -> ACTIVE`), **but** there is no automated retraining pipeline or automatic challenger-vs-champion gate blocking `VALIDATED`.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:294-303
- backend/apps/ml_models/registry.py:37-150

Execution flow:
Newly trained models cannot bypass `VALIDATED -> APPROVED -> ACTIVE`.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
No automated retraining workflow enforces champion-beating before candidate registration.

Missing components:
Automated retraining gate requiring challenger > champion on shared held-out data.

Dependencies:
`registry.py`.

Recommended next action:
Require challenger comparison pass inside any automated retraining workflow.

### Q24 — Champion-versus-challenger evaluation before replacement

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`compare_champion_vs_challenger` (`POST /ml/models/compare/`) exists, **but** `transition_model_state(..., ACTIVE)` (`registry.py:55-64`) does NOT enforce running or passing `compare_champion_vs_challenger` before replacing the active champion!

Evidence:
- backend/apps/ml_models/registry.py:55-64 (`transition_model_state` promotes any `APPROVED`/`SHADOW_DEPLOYED` model to `ACTIVE` without checking `compare_champion_vs_challenger`)
- backend/apps/ml_models/registry.py:80-150 (`compare_champion_vs_challenger`)

Execution flow:
Comparison is an optional advisory endpoint rather than an enforced promotion gate.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
An operator can deploy an `APPROVED` challenger that is worse than the current champion.

Missing components:
Record comparison result on `RegisteredModel` and optionally enforce beat-champion check before `ACTIVE`.

Dependencies:
`registry.py`.

Recommended next action:
Require passing `compare_champion_vs_challenger` (or explicit force flag) before `ACTIVE` promotion.

### Q25 — Dedicated Noir-Learn component or equivalent functionality

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`Capability.NOIR_LEARN` exists only as a placeholder constant in `intelligence/contracts.py:20` (mapped to `DeterministicUnavailableProvider`) and in the docstring of `ml_models/registry.py:1`. No automated continuous-learning loop (`Noir-Learn`) exists.

Evidence:
- backend/apps/intelligence/contracts.py:20 (`NOIR_LEARN = 'Noir-Learn'`)
- backend/apps/ml_models/registry.py:1 (module docstring only)

Execution flow:
Only manual model registry, drift monitoring, and rollback exist; no autonomous continuous learning component exists.

Runtime verification:
Confirmed by static inspection.

Limitations:
No automated dataset refresh -> retrain -> shadow -> gated promotion loop.

Missing components:
`Noir-Learn` orchestrator managing continuous dataset refresh and challenger validation.

Dependencies:
`apps.ml_models`, `apps.telemetry`, `apps.lab`.

Recommended next action:
Build `Noir-Learn` pipeline once real-world `TelemetryDatasetExport` training is supported.

### Q26 — Protection against uncontrolled self-modification

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
No model can self-train, self-promote, or modify policies autonomously: promotion to `APPROVED`/`ACTIVE` requires explicit API/CLI user calls, SHA-256 verification, atomic transitions, `NoirPolicyEngine` overrides invalid actions, and safety rules are decoupled from ML.

Evidence:
- backend/apps/ml_models/registry.py:37-77
- backend/apps/intelligence/policies.py:16-166
- backend/apps/campaigns/safety.py:25-219

Execution flow:
Human approval gates and deterministic safety layers prevent any autonomous self-modification.

Runtime verification:
Passed in `ml_models/tests.py`, `intelligence/tests.py`, and `campaigns/tests.py`.

Limitations:
None.

Missing components:
Keep human-in-the-loop approval mandatory when `Noir-Learn` retraining is added.

Dependencies:
`registry.py`, `CampaignSafetyEngine`.

Recommended next action:
Maintain strict human sign-off before promoting any retrained challenger to `ACTIVE`.

### Category R — Removal of external AI dependencies

### R01 — Inventory of all external AI providers

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L5
Intelligence type: Conventional software automation

Description:
Verified across the entire repository: **zero** external AI provider SDKs or API clients exist in `backend/`, `cli/`, `frontend/src/`, or `noir-lab/`. Only an unreferenced stale `@google/genai` entry remains in `frontend/package-lock.json` & `bun.lock` (absent from `package.json`).

Evidence:
- backend/requirements.txt:1-23 (no `openai`, `anthropic`, `google-genai`, `groq`, `ollama`)
- frontend/package.json:15-40 (no AI SDKs)
- frontend/package-lock.json & frontend/bun.lock (stale `@google/genai` lock entry only; 0 imports in `frontend/src/`)

Execution flow:
Exhaustive grep across `backend/`, `cli/`, `frontend/src/`, `noir-lab/` confirms zero external LLM SDK imports or HTTP calls.

Runtime verification:
Verified by codebase grep and `manage.py test apps` (tests explicitly assert zero network calls).

Limitations:
Stale `@google/genai` entry in `frontend/package-lock.json` / `bun.lock`.

Missing components:
Clean `frontend/package-lock.json` on next lockfile refresh.

Dependencies:
None.

Recommended next action:
Regenerate `frontend/package-lock.json` when convenient to drop unused `@google/genai`.

### R02 — Identification of all external LLM calls

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L5
Intelligence type: Conventional software automation

Description:
Confirmed **zero** external LLM API calls anywhere in runtime code. References to `OPENAI_API_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY`, and `OLLAMA_HOST` appear exclusively inside automated tests asserting zero outbound calls.

Evidence:
- backend/apps/intelligence/tests.py:223
- backend/apps/projects/test_requirements.py:16
- backend/apps/projects/test_ai_recommendations.py:16,35
- backend/apps/projects/test_case_history.py:22
- backend/apps/projects/test_regression_drafts.py:29

Execution flow:
Tests clear provider env vars and mock `requests.post`/`requests.request` to fail if called.

Runtime verification:
Passed in `manage.py test apps`.

Limitations:
None.

Missing components:
None.

Dependencies:
None.

Recommended next action:
Keep outbound-network-blocking tests in CI.

### R03 — Identification of OpenAI API dependencies

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L5
Intelligence type: Conventional software automation

Description:
Confirmed **zero** OpenAI API dependencies (`openai` package absent, zero `api.openai.com` URLs, `OPENAI_API_KEY` referenced only in negative tests).

Evidence:
- backend/requirements.txt
- backend/apps/intelligence/tests.py:223

Execution flow:
Codebase has no OpenAI dependency.

Runtime verification:
Passed in `manage.py test apps`.

Limitations:
None.

Missing components:
None.

Dependencies:
None.

Recommended next action:
No action needed.

### R04 — Local replacement for prediction-related LLM decisions

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
Prediction-related execution decisions are handled locally by `NoirPredictTrainer`/`NoirPredictPredictor` (`LogisticRegression` + `PlattCalibrator`), `evaluate_statistical_evidence`, and `NoirPolicyEngine` (`DeterministicUnavailableProvider` when ML unavailable).

Evidence:
- backend/apps/ml_models/predict_pipeline.py:1-515
- backend/apps/ml_models/adaptive_engine.py:15-212
- backend/apps/intelligence/policies.py:16-166

Execution flow:
Runs 100% locally in Python/NumPy/scikit-learn.

Runtime verification:
Passed in `ml_models/tests.py` and `intelligence/tests.py`.

Limitations:
Phase 7 `LoopReview` is not yet wired to `NoirPredictPredictor`.

Missing components:
Wire `NoirPredictPredictor` into `DeterministicExecutionController`.

Dependencies:
`scikit-learn`, `numpy`.

Recommended next action:
Bridge `DeterministicExecutionController` to local `NoirPredictPredictor`.

### R05 — Local replacement for anomaly analysis decisions

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
Anomaly detection and scoring run 100% locally via `AnomalyDetector` (`IsolationForest` + MAD/IQR contextual baselines) and `FindingDetector` (`chaos_reporting.py`).

Evidence:
- backend/apps/ml_models/detect_pipeline.py:1-437
- backend/apps/projects/chaos_reporting.py:329-715

Execution flow:
Zero external AI calls; runs locally in Python/NumPy.

Runtime verification:
Passed in `ml_models/tests.py` and `test_report_engine.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`scikit-learn`, `numpy`.

Recommended next action:
Keep local statistical + IsolationForest pipeline.

### R06 — Local replacement for diagnostic decisions

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Deterministic rule-based intelligence

Description:
Chaos diagnostics (`RootCauseIndicator`), regression failure summaries (`build_failure_group_summary`), and decision explanations (`DecisionExplanation`) operate locally via deterministic rules — **however**, ML-powered `Noir-Diagnose` is not implemented yet.

Evidence:
- backend/apps/projects/chaos_reporting.py:717-779
- backend/apps/intelligence/reporting.py:16-214

Execution flow:
Operates offline deterministically without LLMs.

Runtime verification:
Passed in `test_report_engine.py`, `test_case_history.py`, `intelligence/tests.py`.

Limitations:
No ML diagnosis model (`Noir-Diagnose`) exists yet; general regression failures only get message-count summaries.

Missing components:
Local `Noir-Diagnose` multi-class model.

Dependencies:
`chaos_reporting.py`, `intelligence/reporting.py`.

Recommended next action:
Implement local `Noir-Diagnose` classifier.

### R07 — Local replacement for experiment planning decisions

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (rule-based + numerical search)

Description:
`ExperimentRecommendationsView` (`templates.recommend_chaos_experiments`), `PullRequestTestSelectionView` (`pr_selection.py`), and `breakpoint_campaign.py` operate 100% locally via deterministic heuristics and linear interpolation — **however**, ML-based `Noir-Plan` does not exist yet.

Evidence:
- backend/apps/intelligence/templates.py:298-368
- backend/apps/projects/pr_selection.py:106-169
- noir-lab/breakpoint_campaign.py:79-105

Execution flow:
Runs offline without LLMs.

Runtime verification:
Passed in `test_ai_recommendations.py`, `test_case_history.py`, `lab/tests.py`.

Limitations:
Heuristic coverage-gap & 1D numerical search only; no ML utility planner.

Missing components:
Local `Noir-Plan` prioritization model.

Dependencies:
`templates.py`, `pr_selection.py`, `breakpoint_campaign.py`.

Recommended next action:
Enhance local planner with cost and `Noir-Predict` risk weighting.

### R08 — Local alternative for regression generation

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`intelligence/templates.py` (`FAULT_TEMPLATES`, `SUPPORTED_REQUIREMENT_TEMPLATES`) and `regression_execution.py` (`render`) generate drafts and pytest assertions locally without LLMs — **however**, natural-language requirements outside 5 keyword templates fail with `400 structured_input_required` and require manual developer structuring.

Evidence:
- backend/apps/intelligence/templates.py:19-273
- backend/apps/projects/regression_execution.py:16-43
- docs/phase-7-intelligence-architecture.md:25

Execution flow:
Deterministic templates map known fault types and 5 behavioral requirement patterns into drafts.

Runtime verification:
Passed in `test_regression_drafts.py`, `test_requirements.py`, `test_regression_execution.py`.

Limitations:
Cannot parse arbitrary natural-language specs or synthesize complex multi-step test bodies automatically.

Missing components:
Optional local small language model (SLM) or expanded local NLP grammar if arbitrary NL parsing is required.

Dependencies:
`intelligence.templates`, `regression_execution.py`.

Recommended next action:
Document supported templates clearly or add optional local grammar/SLM adapter.

### R09 — Local alternative for natural-language explanations

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Structured template strings in `intelligence/reporting.py`, `chaos_reporting.py`, `ml_models/adaptive_engine.py`, `detect_pipeline.py`, and `pr_selection.py` generate clear, deterministic, evidence-grounded explanations locally without LLMs.

Evidence:
- backend/apps/intelligence/reporting.py:16-214
- backend/apps/projects/chaos_reporting.py:717-895

Execution flow:
Formats observed facts, uncertainties, and next checks deterministically.

Runtime verification:
Passed in `intelligence/tests.py` and `test_report_engine.py`.

Limitations:
Fixed phrasing templates rather than free-form conversational prose.

Missing components:
None (deterministic explanations are preferred for auditability).

Dependencies:
`intelligence/reporting.py`.

Recommended next action:
Keep deterministic, evidence-cited explanation formatting.

### R10 — Offline inference

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
`NoirPredictPredictor` and `AnomalyDetector` perform all inference locally in CPU memory (`numpy` + DB-stored JSON weights) with zero external network calls.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:371-515
- backend/apps/ml_models/detect_pipeline.py:252-437

Execution flow:
Executes inside local Django backend (`PredictionRequest.offline_only=True` in `intelligence/contracts.py:42`).

Runtime verification:
Passed in `ml_models/tests.py` and `intelligence/tests.py`.

Limitations:
CLI still calls local/remote Django backend HTTP API rather than embedding NumPy/ONNX in Go.

Missing components:
Embedded Go inference only if running CLI completely without Django backend.

Dependencies:
`numpy`, local SQLite/Postgres.

Recommended next action:
Keep `offline_only=True` invariant enforced.

### R11 — Offline training

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
`NoirPredictTrainer` and `NoirDetectTrainer` train locally offline on `LabDatasetVersion` using `scikit-learn`.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:187-368
- backend/apps/ml_models/detect_pipeline.py:57-249

Execution flow:
Requires zero internet connectivity or external AI services.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`scikit-learn`, `numpy`.

Recommended next action:
Keep training completely offline.

### R12 — Offline execution policy

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
`NoirPolicyEngine` (`intelligence/policies.py`) and `AdaptiveDecisionArbiter` (`ml_models/adaptive_engine.py`) evaluate execution policies completely offline.

Evidence:
- backend/apps/intelligence/policies.py:16-166
- backend/apps/ml_models/adaptive_engine.py:15-212

Execution flow:
All rule, statistical, and ML policy checks run locally.

Runtime verification:
Passed in `intelligence/tests.py` and `ml_models/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`NoirPolicyEngine`, `AdaptiveDecisionArbiter`.

Recommended next action:
Preserve offline execution guarantee.

### R13 — Functionality without external AI API credentials

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L5
Intelligence type: Conventional software automation

Description:
All Noir backend, frontend, Lab, ML, and CLI workflows operate with zero `OPENAI_API_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY`, or `OLLAMA_HOST` credentials configured.

Evidence:
- docs/testing-ai-phases.md:3
- backend/apps/intelligence/tests.py:223
- backend/apps/projects/test_requirements.py:16

Execution flow:
No AI API key is read anywhere in production code.

Runtime verification:
Verified by running all 164 backend tests and 25 Go CLI tests in a credential-free local environment.

Limitations:
None.

Missing components:
None.

Dependencies:
None.

Recommended next action:
Keep credential-free operation as a CI invariant.

### R14 — Functionality without network connectivity

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Backend ML/intelligence/Lab/campaign pipelines, `python3 noir-lab/breakpoint_campaign.py`, and `noir status`/`config`/`scan`/`fault list` work with zero internet access (local loopback only); **however**, Go CLI defaults to `https://api.amalskumar.dev` unless `--local` / `NOIR_API_URL` is passed, `noir fault inject` network fallback pulls `gaiadocker/iproute2` or `alpine` (`apk add iproute2`) if `tc` isn't installed in the target container, and OAuth login requires external GitHub/Google.

Evidence:
- cli/internal/config/config.go:20 (`https://api.amalskumar.dev`)
- cli/internal/docker/manager.go:395-430 (falls back to Docker hub `gaiadocker/iproute2` / `alpine`)
- scripts/dev.sh:1-25 (runs completely locally on 127.0.0.1)

Execution flow:
With local Django backend (`--local`) and pre-installed `iproute2`, entire Noir stack runs air-gapped.

Runtime verification:
Verified offline Django test run (164 tests) and `python3 noir-lab/breakpoint_campaign.py`.

Limitations:
Target containers lacking `tc` trigger `docker run` pulling `gaiadocker/iproute2` or `alpine` (`apk add`); default CLI URL points to remote host unless `--local` is used.

Missing components:
Pre-built local netem sidecar image / offline warning when `tc` image is missing locally.

Dependencies:
Local Django server, Docker images.

Recommended next action:
Use `--local` and pre-cache `iproute2` image for fully air-gapped environments.

### R15 — Optional provider abstraction

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Conventional software automation

Description:
`apps/intelligence/interfaces.py` defines `IntelligenceProvider`, `IntelligenceProviderRegistry`, and `DeterministicUnavailableProvider`, **but** no `NoirPredictProvider`, `NoirDetectProvider`, or optional external/local LLM provider implements `IntelligenceProvider` — `default_registry` is unused by `apps/ml_models`.

Evidence:
- backend/apps/intelligence/interfaces.py:1-140
- backend/apps/ml_models/predict_pipeline.py (does not subclass `IntelligenceProvider`)

Execution flow:
Defines abstract `predict()` and `health()` interface with `default_registry` singleton.

Runtime verification:
Verified via `intelligence/tests.py` (using test-only fake providers).

Limitations:
Abstraction exists in `apps/intelligence`, while actual ML models in `apps/ml_models` bypass it.

Missing components:
Adapter registering `NoirPredictPredictor` into `default_registry`.

Dependencies:
`apps.intelligence.interfaces`, `apps.ml_models`.

Recommended next action:
Implement `NoirPredictIntelligenceProvider` bridging `interfaces.py` and `ml_models`.

### R16 — Graceful external provider failure handling

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
While no external AI providers are called, `DeterministicExecutionController` (`intelligence/controller.py:124-160`) catches any `IntelligenceProvider` exception or invalid/fabricated `PredictionResponse`, intercepts it, and falls back to `DeterministicUnavailableProvider` + `NoirPolicyEngine`; OAuth HTTP clients (`github.py`, `google.py`) handle timeouts/errors.

Evidence:
- backend/apps/intelligence/controller.py:124-160
- backend/apps/intelligence/tests.py (`test_invalid_ml_response_is_intercepted_safely`)

Execution flow:
Interception & deterministic fallback tested explicitly with mock invalid/raising providers.

Runtime verification:
Passed in `intelligence/tests.py`.

Limitations:
`GithubOAuthService.authenticate` (`accounts/services/github.py:37,88`) returns unimported `Response(...)` on error instead of raising, which would cause `NameError` on upstream GitHub failure.

Missing components:
Fix `accounts/services/github.py` error handling.

Dependencies:
`DeterministicExecutionController`, `github.py`.

Recommended next action:
Fix `NameError` in `accounts/services/github.py` error paths.

### R17 — Clear separation between locally powered and externally powered features

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L5
Intelligence type: Conventional software automation

Description:
Explicitly documented in `docs/phase-7-intelligence-architecture.md` and `docs/testing-ai-phases.md`, and enforced by `engine_mode` (`deterministic_local_policy`), `ml_model_available`, `offline_only=True`, and zero external AI dependencies.

Evidence:
- docs/phase-7-intelligence-architecture.md:1-26
- docs/testing-ai-phases.md:1-21
- backend/apps/intelligence/contracts.py:42

Execution flow:
100% of implemented intelligence runs locally (`0` external AI dependencies).

Runtime verification:
Passed in `manage.py test apps`.

Limitations:
Only OAuth login (`github.py`/`google.py`) and remote backend sync (`api.amalskumar.dev`) are external network features.

Missing components:
None.

Dependencies:
None.

Recommended next action:
Keep external AI zero-dependency status explicit in docs.

### R18 — Verification of whether Noir is genuinely independent of external AI services

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L5
Intelligence type: Conventional software automation

Description:
Verified: Noir is **100% independent of external AI services** (zero OpenAI/Anthropic/Gemini/Groq/Ollama runtime calls or SDKs). Trade-off: features requiring open-ended natural-language understanding (`A19` arbitrary NL requirements, `A01` non-template faults) fall back to strict deterministic templates or `400 structured_input_required`.

Evidence:
- backend/requirements.txt
- frontend/package.json
- backend/apps/intelligence/templates.py
- backend/apps/ml_models/

Execution flow:
All 164 backend tests and 25 Go CLI tests execute completely offline from external AI providers.

Runtime verification:
Verified via full backend & CLI test suites (`164/164` and `25/25`).

Limitations:
Open-ended NL generation/diagnosis is constrained by deterministic templates until local SLMs or broader ML models (`Noir-Diagnose`, `Noir-Plan`) are built.

Missing components:
Local `Noir-Diagnose` and `Noir-Plan` models.

Dependencies:
None.

Recommended next action:
Maintain external-AI independence while building local `Noir-Diagnose` and `Noir-Plan`.

### Category S — CLI intelligence integration

### S01 — CLI command: `noir sync`

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Registered in `root.go:48` (`cli/cmd/sync.go:19-112`). Flags: `-p/--path` (default `.`). Requires connected workspace & auth tokens; runs `lynx.ProfileProject` + `detector.DiscoverProjectContainers`, `POST /api/project/{code}/profile/`, writes `.noir/project.json` & `.noir/cache/containers.json`. No `--json` flag; exits `1` on Lynx/API error, `0` on success.

Evidence:
- cli/cmd/sync.go:19-112
- cli/cmd/root.go:48
- POST `/api/project/{code}/profile/`

Execution flow:
Profiles repo stack and Docker containers locally, then syncs profile JSON to backend.

Runtime verification:
Static-verified in `sync.go`; underlying Lynx and Docker detectors pass Go unit tests (`make -C cli test`); no dedicated `sync_test.go`.

Limitations:
No `--json` output flag and no `sync_test.go` command unit test.

Missing components:
Unit test for `sync` command.

Dependencies:
`cli/internal/lynx`, `cli/internal/detector`, backend `/profile/`.

Recommended next action:
Add `sync_test.go` mocking `/api/project/{code}/profile/`.

### S02 — CLI command: `noir test`

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Conventional software automation

Description:
Registered in `root.go:45` (`cli/cmd/test.go:19-123`). Flag: `-c/--command`. Auth/connection optional (runs locally offline; uploads to `POST /api/project/test-runs/` if connected+authed). Exits with subprocess exit code. **BUG**: omits `'status'` in POST body (`test.go:77-86`), so failed runs are recorded by backend (`projects/views.py:240`) with `status='passed'`!

Evidence:
- cli/cmd/test.go:19-123
- backend/apps/projects/views.py:240 (`test_status = request.data.get('status', TestRun.Status.PASSED)`)
- POST `/api/project/test-runs/`

Execution flow:
Detects test suite via `detector.FindTestFiles`, runs `sh -c <cmd>`, and posts summary to backend.

Runtime verification:
Static-verified; `detector` passes Go unit tests; no `test_test.go` for `test.go`.

Limitations:
Missing `'status'` field causes failed test runs to be stored as `'passed'` on backend; no `--json` flag.

Missing components:
Add `'status': 'passed'|'failed'` in `test.go:77-86` and add unit test.

Dependencies:
`cli/internal/detector`, `TestRunListCreateView`.

Recommended next action:
Fix missing `status` field in `cli/cmd/test.go:77-86`.

### S03 — CLI command: `noir regression`

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Registered via `regression.go:454` (`Args: ExactArgs(4)`). Flags: `--requirement`, `--environment`, `--series`, `--attempt`, `--command`, `--adaptive`, `--ai-loop`. Requires auth, connected project, git repo, pytest. Calls `GET/POST .../test-drafts/<idx>/pilot/` and `POST .../telemetry/ingest/`. Validates SHA-256 digest & `^def (test_\w+)\(`; exits `2` on error, `1` on fail, `0` on pass.

Evidence:
- cli/cmd/regression.go:27-459
- cli/cmd/regression_test.go:1-375 (7 tests)

Execution flow:
Verifies local file digest against backend approval, runs pytest with JUnit XML, uploads run + telemetry.

Runtime verification:
Passed in `make -C cli test` (`regression_test.go`: 7/7 tests pass).

Limitations:
Host execution without container sandbox; no `--json` flag.

Missing components:
Containerized execution sandbox.

Dependencies:
Git, `pytest`, backend `/pilot/` & `/telemetry/ingest/`.

Recommended next action:
Consider `--json` output flag and sandboxed pytest option.

### S04 — CLI command: `noir regression --ai-loop`

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Compatibility alias for `--adaptive <1..20>` (`cli/cmd/regression.go:390-453`, prints deprecation notice to stderr). Executes repeated attempts calling `POST .../pilot/review/` (65s timeout) and validating decisions against `enabledPhase7Decisions`. **Note**: Backend `LoopReview` executes Phase 7 deterministic `NoirPolicyEngine` (`model_available=False`), NOT ML inference.

Evidence:
- cli/cmd/regression.go:100-190,390-453
- cli/cmd/regression_test.go:1-375
- POST `/api/project/{id}/{faults|requirements}/{sid}/test-drafts/{idx}/pilot/review/`

Execution flow:
Runs loop up to `N` attempts, printing controller review JSON and stopping on failure/error/cancel/budget.

Runtime verification:
Passed in `make -C cli test` (`TestAdaptiveLoopFixedBudgetCompletion`, `StopsOnAssertionFailureAfterPass`, `StopsOnBackendUnavailableOrInvalidDecision`, `CancellationStopsSafely`, `AdaptiveFlagCompatibilityValidation`, `StopsOnRunnerError`).

Limitations:
Disconnected from `ml_models` (`Noir-Predict`), so `--ai-loop` runs deterministic fixed-budget policy only.

Missing components:
Wire `LoopReview` / `DeterministicExecutionController` to `NoirPredictPredictor` when an `ACTIVE` model exists.

Dependencies:
`LoopReview`, `DeterministicExecutionController`.

Recommended next action:
Connect `LoopReview` to `AdaptiveDecisionArbiter` / `NoirPredictPredictor`.

### S05 — CLI command: `noir recommend`

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Registered in `recommend.go:72` (`Use: 'recommend --base <revision>'`, `NoArgs`). Flags: `--base` (required), `--environment`. Requires auth, connected project, git repo, `noir.test-map.json`. Calls `POST /api/project/{id}/test-selection/`. Always prints JSON (`recommend.go:65-66`); exits `1` on error (including empty `git diff`).

Evidence:
- cli/cmd/recommend.go:17-73
- POST `/api/project/{id}/test-selection/`

Execution flow:
Computes `git diff --name-only <base>...HEAD`, loads `noir.test-map.json`, sends to backend, outputs ranked tests JSON.

Runtime verification:
Backend endpoint verified in `test_case_history.py`; **no Go unit tests** exist for `recommend.go`.

Limitations:
Errors if `git diff` has zero changed files (`L58-60`); Cobra `Use` string includes `--base <revision>`; does not execute recommended tests.

Missing components:
Go unit tests in `cli/cmd/`, graceful empty-diff handling, optional `--run` flag.

Dependencies:
Git, `noir.test-map.json`, `PullRequestTestSelectionView`.

Recommended next action:
Add `recommend_test.go` and fix empty-diff UX.

### S06 — CLI command: `noir campaign`

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Autonomous orchestration

Description:
Registered in `campaign.go:474` with persistent `--json` and 7 subcommands (`create`, `run`, `status`, `pause`, `resume`, `cancel`, `report`). Requires auth + connected project (`run` also requires git + pytest). Calls `/api/project/{id}/campaigns/...`. **BUG**: `campaign create --mode` sends `execution_mode`, which `CampaignCreateSerializer` silently drops!

Evidence:
- cli/cmd/campaign.go:35-475
- cli/cmd/campaign_test.go:1-140 (3 tests)
- cli/cmd/intelligence_phases_test.go:12,44-65
- backend/apps/campaigns/serializers.py:27-53 (omits `execution_mode`)

Execution flow:
`campaign run` registers heartbeat, starts campaign, polls `/dispatch/`, acknowledges leases, verifies SHA-256, runs pytest + telemetry ingest, submits results, and verifies cleanup.

Runtime verification:
Passed in `make -C cli test` (`TestCampaignWorkerLoopExecutesAndCompletes`, `RejectsTamperedLocalTestFile`, `CommandsRegistered`, `StatusSummaryShowsExecutionMode`).

Limitations:
`campaign create --mode` is ignored by backend; `campaign report` ignores `--json` (always JSON); `campaign run` exits `0` cleanly or `1` on failure/cancel/abort.

Missing components:
Add `execution_mode` and `--policy-id` support to `CampaignCreateSerializer` and `campaign create`.

Dependencies:
`CampaignOrchestrator`, `pytest`, Git.

Recommended next action:
Fix `CampaignCreateSerializer` so `--mode` works end-to-end.

### S07 — CLI command: `noir policy inspect`

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Registered under `policyCmd` (`cli/cmd/ml_commands.go:262-278`). Inherits `--json` flag (but always prints indented JSON). Requires auth + connected project; calls `GET /api/project/{id}/ml/policies/`. Exits `1` on error, `0` on success.

Evidence:
- cli/cmd/ml_commands.go:262-278
- cli/cmd/intelligence_phases_test.go:38
- GET `/api/project/{id}/ml/policies/`

Execution flow:
Fetches project adaptive policies, recent 50 decisions, and recent 20 simulations.

Runtime verification:
Command registration tested in `make -C cli test`; backend endpoint tested in `ml_models/tests.py`.

Limitations:
Ignores `--json` flag (always outputs raw JSON instead of summary table).

Missing components:
Human-readable summary output when `--json` is false.

Dependencies:
`AdaptivePoliciesView`.

Recommended next action:
Add formatted table output for non-`--json` invocations.

### S08 — CLI command: `noir policy simulate`

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (ML + statistical)

Description:
Registered under `policyCmd` (`cli/cmd/ml_commands.go:233-260`). Flags: `--mode` (`STATISTICAL_ADAPTIVE`), `--dataset-id` (`0`), `--json`. Requires auth + connected project; calls `POST /api/project/{id}/ml/policies/simulate/` (120s timeout).

Evidence:
- cli/cmd/ml_commands.go:233-260
- cli/cmd/intelligence_phases_test.go:37
- POST `/api/project/{id}/ml/policies/simulate/`

Execution flow:
Replays Lab dataset offline to compare fixed-budget vs adaptive execution and prints savings/missed failures.

Runtime verification:
Command registration tested in `make -C cli test`; backend endpoint tested in `ml_models/tests.py`.

Limitations:
Does not validate `--mode` client-side before POST.

Missing components:
Client-side `--mode` flag validation.

Dependencies:
`AdaptiveSimulateView`, `AdaptivePolicySimulator`.

Recommended next action:
Validate `--mode` enum client-side.

### S09 — CLI command: `noir lab scenarios`

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Registered under `labCmd` (`cli/cmd/lab.go:20-53`). Flag: `--json`. Requires auth + connected project; calls `GET /api/project/{id}/lab/scenarios/`. Prints variants, scenarios, and profiles.

Evidence:
- cli/cmd/lab.go:20-53
- cli/cmd/intelligence_phases_test.go:26
- GET `/api/project/{id}/lab/scenarios/`

Execution flow:
Queries backend Noir Lab catalog and displays formatted summary or JSON.

Runtime verification:
Registration tested in `make -C cli test`; endpoint tested in `lab/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`LabScenariosView`.

Recommended next action:
None.

### S10 — CLI command: `noir lab run`

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Registered under `labCmd` (`cli/cmd/lab.go:57-96`). Flags: `--profile` (`smoke`), `--environment` (`lab-local`), `--variants`, `--scenarios`, `--seed` (`42`), `--timeout` (`300`), `--json`. Calls `POST /api/project/{id}/lab/campaigns/` with custom timeout.

Evidence:
- cli/cmd/lab.go:57-96
- cli/cmd/intelligence_phases_test.go:27,67-86 (`TestLabRunTimeoutFlagAndClientSetTimeout`)

Execution flow:
Executes isolated Noir Lab experiment matrix on backend and prints passed/failed run counts.

Runtime verification:
Registration & timeout tested in `make -C cli test`; execution tested in `lab/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`LabCampaignRunView`, `LabExperimentRunner`.

Recommended next action:
Keep timeout configurable for `extended` matrices.

### S11 — CLI command: `noir lab breakpoint`

Implementation status: PARTIAL
Verification status: VERIFIED_RUNTIME
Maturity level: L2
Intelligence type: Numerical search and optimization

Description:
Registered in uncommitted `cli/cmd/lab.go:205-238`. Flags: `--variant` (`healthy_v1`), `--limit-ms` (`60`), `--workers` (`1`), `--max-delay-ms` (`240`), `--seed` (`42`), `--json`. Requires auth + connected project; calls `POST /api/project/{id}/lab/breakpoint/` (120s timeout). **IMPORTANT**: present in `go run . lab breakpoint`, **absent** from stale prebuilt `./cli/noir` and `~/.local/bin/noir` binaries, and not asserted in `intelligence_phases_test.go`.

Evidence:
- cli/cmd/lab.go:205-238
- docs/lab-breakpoint-campaigns.md:15-20
- POST `/api/project/{id}/lab/breakpoint/`

Execution flow:
Invokes backend `LabBreakpointView` and prints passing/failing delay boundary or JSON.

Runtime verification:
`cd cli && go run . lab --help` confirmed registration; `./cli/noir lab --help` confirmed absent in prebuilt binary; backend endpoint passed in `lab/tests.py`.

Limitations:
Prebuilt binaries stale; missing unit test in `intelligence_phases_test.go`.

Missing components:
Rebuild `cli/noir` (`make build` / `make install`) and add registration/execution test.

Dependencies:
`LabBreakpointView`, `breakpoint_campaign.py`.

Recommended next action:
Rebuild CLI binary and add Go unit test.

### S12 — CLI command: `noir lab dataset build`

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Registered under `labCmd -> datasetCmd` (`cli/cmd/lab.go:105-137`). Flags: `--name`, `--environment` (`lab-local`), `--unseen-variant`, `--seed` (`42`), `--json`. Calls `POST /api/project/{id}/lab/datasets/` (120s timeout).

Evidence:
- cli/cmd/lab.go:105-137
- cli/cmd/intelligence_phases_test.go:28
- POST `/api/project/{id}/lab/datasets/`

Execution flow:
Builds versioned, leakage-checked `LabDatasetVersion` from project's `LabExperimentRun`s.

Runtime verification:
Registration tested in `make -C cli test`; backend tested in `lab/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`LabDatasetsView`, `LabDatasetBuilder`.

Recommended next action:
None.

### S13 — CLI command: `noir lab dataset export`

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Registered under `labCmd -> datasetCmd` (`cli/cmd/lab.go:160-183`, `ExactArgs(1)`). Flags: `--format` (`jsonl`), `--json`. Calls `GET /api/project/{id}/lab/datasets/{id}/export/?export_format=...`.

Evidence:
- cli/cmd/lab.go:160-183
- cli/cmd/intelligence_phases_test.go:28
- GET `/api/project/{id}/lab/datasets/{id}/export/`

Execution flow:
Fetches JSONL or CSV dataset content and prints raw `content` or wrapped JSON.

Runtime verification:
Registration tested in `make -C cli test`; backend tested in `lab/tests.py`.

Limitations:
Does not validate `--format` client-side; does not export real `TelemetryDatasetExport` (`/telemetry/datasets/export/`).

Missing components:
Client-side format validation and `--output` file flag.

Dependencies:
`LabDatasetExportView`.

Recommended next action:
Add `-o/--output` file flag to `noir lab dataset export`.

### S14 — CLI command: `noir model train`

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Registered under `modelCmd` (`cli/cmd/ml_commands.go:48-81`). Flags: `--capability` (`Noir-Predict`), `--name`, `--dataset-id`, `--json`. Calls `POST /api/project/{id}/ml/models/train/` (120s timeout).

Evidence:
- cli/cmd/ml_commands.go:48-81
- cli/cmd/intelligence_phases_test.go:30
- POST `/api/project/{id}/ml/models/train/`

Execution flow:
Trains `Noir-Predict` or `Noir-Detect` on specified/latest `LabDatasetVersion`.

Runtime verification:
Registration tested in `make -C cli test`; backend tested in `ml_models/tests.py`.

Limitations:
Does not expose `--contamination` or hyperparameter flags.

Missing components:
Add `--contamination` flag.

Dependencies:
`ModelTrainView`.

Recommended next action:
Validate `--capability` values client-side.

### S15 — CLI command: `noir model list`

Implementation status: BROKEN
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Conventional software automation

Description:
Registered under `modelCmd` (`cli/cmd/ml_commands.go:25-46`). Flag: `--capability`. Calls `GET /api/project/{id}/ml/models/[?capability=...]`. **BUG**: shares `&capability` Go variable with `trainCmd` and `rollbackCmd`, so `init()` overwrites default `""` to `"Noir-Predict"`, causing `noir model list` to hide all `Noir-Detect` models by default! Also ignores `--json` (always dumps raw JSON).

Evidence:
- cli/cmd/ml_commands.go:23,25-46,79,192 (shared `capability` var overwritten in `init()`)
- GET `/api/project/{id}/ml/models/`

Execution flow:
Queries `RegisteredModel` list for the active project.

Runtime verification:
Confirmed by static inspection of `ml_commands.go:23,46,79,192`; NOT covered in `intelligence_phases_test.go`.

Limitations:
Default invocation silently omits `Noir-Detect` models; always dumps raw JSON.

Missing components:
Give `listModelCmd` its own `listCapability` string variable and add formatted summary table.

Dependencies:
`ModelListView`.

Recommended next action:
Fix shared `capability` variable bug in `cli/cmd/ml_commands.go:23-46` and add unit test.

### S16 — CLI command: `noir model inspect`

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Registered under `modelCmd` (`cli/cmd/ml_commands.go:83-100`, `ExactArgs(1)`). Calls `GET /api/project/{id}/ml/models/{id}/`. Always prints JSON (ignores `--json`).

Evidence:
- cli/cmd/ml_commands.go:83-100
- GET `/api/project/{id}/ml/models/{id}/`

Execution flow:
Retrieves metrics, calibration, promotion events, and drift reports for a model ID.

Runtime verification:
Static-verified in `ml_commands.go`; backend endpoint tested in `ml_models/tests.py`; not in `intelligence_phases_test.go`.

Limitations:
Always outputs raw JSON; does not validate numeric `<model-id>` client-side.

Missing components:
Formatted summary view + `strconv.Atoi` arg validation + CLI test.

Dependencies:
`ModelDetailView`.

Recommended next action:
Add `strconv.Atoi` validation and summary table.

### S17 — CLI command: `noir model approve`

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Registered under `modelCmd` via `makeTransitionCmd('approve', 'APPROVED', ...)` (`cli/cmd/ml_commands.go:102-132`, `ExactArgs(1)`). Supports `--json`; calls `POST /api/project/{id}/ml/models/{id}/transition/`.

Evidence:
- cli/cmd/ml_commands.go:102-132
- POST `/api/project/{id}/ml/models/{id}/transition/`

Execution flow:
Transitions `VALIDATED -> APPROVED`.

Runtime verification:
Static-verified in `ml_commands.go`; backend tested in `ml_models/tests.py`; not asserted in `intelligence_phases_test.go`.

Limitations:
No numeric check on `<model-id>` before URL construction.

Missing components:
Add `strconv.Atoi` validation and registration test.

Dependencies:
`ModelTransitionView`.

Recommended next action:
Validate `<model-id>` as integer.

### S18 — CLI command: `noir model shadow`

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Registered under `modelCmd` via `makeTransitionCmd('shadow', 'SHADOW_DEPLOYED', ...)` (`cli/cmd/ml_commands.go:102-132`, `ExactArgs(1)`). Supports `--json`; calls `POST /api/project/{id}/ml/models/{id}/transition/`.

Evidence:
- cli/cmd/ml_commands.go:102-132
- POST `/api/project/{id}/ml/models/{id}/transition/`

Execution flow:
Transitions `APPROVED -> SHADOW_DEPLOYED`.

Runtime verification:
Static-verified in `ml_commands.go`; backend tested in `ml_models/tests.py`; not asserted in `intelligence_phases_test.go`.

Limitations:
No `strconv.Atoi` check on `<model-id>`.

Missing components:
Add `strconv.Atoi` validation and CLI unit test.

Dependencies:
`ModelTransitionView`.

Recommended next action:
Validate `<model-id>` as integer.

### S19 — CLI command: `noir model deploy`

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Registered under `modelCmd` via `makeTransitionCmd('deploy', 'ACTIVE', ...)` (`cli/cmd/ml_commands.go:102-132`, `ExactArgs(1)`). Supports `--json`; calls `POST /api/project/{id}/ml/models/{id}/transition/`.

Evidence:
- cli/cmd/ml_commands.go:102-132
- cli/cmd/intelligence_phases_test.go:33
- POST `/api/project/{id}/ml/models/{id}/transition/`

Execution flow:
Promotes `APPROVED`/`SHADOW_DEPLOYED` model to `ACTIVE` champion.

Runtime verification:
Registration tested in `make -C cli test`; backend tested in `ml_models/tests.py`.

Limitations:
No `strconv.Atoi` check on `<model-id>`.

Missing components:
Add `strconv.Atoi` validation.

Dependencies:
`ModelTransitionView`.

Recommended next action:
Validate `<model-id>` as integer.

### S20 — CLI command: `noir model monitor`

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Statistical prediction

Description:
Registered under `modelCmd` (`cli/cmd/ml_commands.go:195-221`, `ExactArgs(1)`). Flags: `--auto-quarantine` (`false`), `--json`. Calls `POST /api/project/{id}/ml/models/{id}/monitor/`.

Evidence:
- cli/cmd/ml_commands.go:195-221
- cli/cmd/intelligence_phases_test.go:35
- POST `/api/project/{id}/ml/models/{id}/monitor/`

Execution flow:
Runs drift & shadow calibration monitoring and optionally auto-quarantines on critical drift.

Runtime verification:
Registration tested in `make -C cli test`; backend tested in `ml_models/tests.py`.

Limitations:
No `strconv.Atoi` check on `<model-id>`.

Missing components:
Add `strconv.Atoi` validation.

Dependencies:
`ModelMonitoringView`.

Recommended next action:
Validate `<model-id>` as integer.

### S21 — CLI command: `noir model compare`

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Registered under `modelCmd` (`cli/cmd/ml_commands.go:134-162`, `ExactArgs(1)`). Flags: `--champion-id` (`0`), `--json`. Validates `<challenger-id>` via `strconv.Atoi` and calls `POST /api/project/{id}/ml/models/compare/`.

Evidence:
- cli/cmd/ml_commands.go:134-162
- cli/cmd/intelligence_phases_test.go:32
- POST `/api/project/{id}/ml/models/compare/`

Execution flow:
Compares challenger against active/specified champion and prints `recommended_action` and `brier_improvement`.

Runtime verification:
Registration tested in `make -C cli test`; backend tested in `ml_models/tests.py`.

Limitations:
Summary printout assumes `brier_improvement` (not tailored for `Noir-Detect`).

Missing components:
Format `Noir-Detect` metrics when comparing anomaly models.

Dependencies:
`ModelCompareView`.

Recommended next action:
Support `Noir-Detect` summary output.

### S22 — CLI command: `noir model quarantine`

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Registered under `modelCmd` via `makeTransitionCmd('quarantine', 'QUARANTINED', ...)` (`cli/cmd/ml_commands.go:102-132`, `ExactArgs(1)`). Supports `--json`; calls `POST /api/project/{id}/ml/models/{id}/transition/`.

Evidence:
- cli/cmd/ml_commands.go:102-132
- POST `/api/project/{id}/ml/models/{id}/transition/`

Execution flow:
Quarantines model version.

Runtime verification:
Static-verified in `ml_commands.go`; backend tested in `ml_models/tests.py`; not asserted in `intelligence_phases_test.go`.

Limitations:
No `--reason` flag to pass `quarantine_reason` (API accepts `reason`!) and no `strconv.Atoi` check.

Missing components:
Add `--reason` flag and `strconv.Atoi` validation.

Dependencies:
`ModelTransitionView`.

Recommended next action:
Add `--reason` flag to `noir model quarantine`.

### S23 — CLI command: `noir model rollback`

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Registered under `modelCmd` (`cli/cmd/ml_commands.go:164-193`, `RangeArgs(0, 1)`). Flags: `--capability` (`Noir-Predict`), `--json`. Validates optional `[model-id]` via `strconv.Atoi` and calls `POST /api/project/{id}/ml/models/rollback/`.

Evidence:
- cli/cmd/ml_commands.go:164-193
- cli/cmd/intelligence_phases_test.go:34
- POST `/api/project/{id}/ml/models/rollback/`

Execution flow:
Rolls back active champion to previous healthy non-quarantined version.

Runtime verification:
Registration tested in `make -C cli test`; backend tested in `ml_models/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`ModelRollbackView`.

Recommended next action:
Keep rollback covered by integration tests.

### S24 — CLI command: `noir anomaly list`

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Registered under `anomalyCmd` (`cli/cmd/ml_commands.go:290-307`). Calls `GET /api/project/{id}/ml/anomalies/`. Always outputs JSON (ignores `--json`).

Evidence:
- cli/cmd/ml_commands.go:290-307
- cli/cmd/intelligence_phases_test.go:40
- GET `/api/project/{id}/ml/anomalies/`

Execution flow:
Retrieves persistent `AnomalyEvent`s and `AnomalyBaseline` count.

Runtime verification:
Registration tested in `make -C cli test`; backend tested in `ml_models/tests.py`.

Limitations:
Always dumps JSON even without `--json`.

Missing components:
Summary table formatting when `--json` is false.

Dependencies:
`AnomalyListAssessView`.

Recommended next action:
Add human-readable table formatter for `noir anomaly list`.

### S25 — CLI command: `noir anomaly action`

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Registered under `anomalyCmd` (`cli/cmd/ml_commands.go:309-334`, `ExactArgs(1)`). Flags: `--action` (`acknowledge`), `--json`. Calls `POST /api/project/{id}/ml/anomalies/{id}/action/`.

Evidence:
- cli/cmd/ml_commands.go:309-334
- cli/cmd/intelligence_phases_test.go:41
- POST `/api/project/{id}/ml/anomalies/{id}/action/`

Execution flow:
Applies `acknowledge`, `resolve`, or `dismiss` to an `AnomalyEvent`.

Runtime verification:
Registration tested in `make -C cli test`; backend tested in `ml_models/tests.py`.

Limitations:
No client-side `--action` enum or `strconv.Atoi` event-ID validation.

Missing components:
Validate `--action` and event ID client-side.

Dependencies:
`AnomalyEventActionView`.

Recommended next action:
Add client-side enum check on `--action`.

### S26 — CLI command: `noir lab dataset validate` (discovered)

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Supporting ML infrastructure

Description:
Registered under `labCmd -> datasetCmd` (`cli/cmd/lab.go:139-158`, `ExactArgs(1)`). Supports `--json`. Calls `POST /api/project/{id}/lab/datasets/{id}/validate/`.

Evidence:
- cli/cmd/lab.go:139-158
- cli/cmd/intelligence_phases_test.go:28
- POST `/api/project/{id}/lab/datasets/{id}/validate/`

Execution flow:
Re-runs schema & leakage checks on an existing `LabDatasetVersion`.

Runtime verification:
Registration tested in `make -C cli test`; backend tested in `lab/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`LabDatasetValidateView`.

Recommended next action:
None.

### S27 — CLI command: `noir lab report` (discovered)

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Conventional software automation

Description:
Registered under `labCmd` (`cli/cmd/lab.go:185-202`). Calls `GET /api/project/{id}/lab/datasets/`. Because backend returns a JSON array (`[]any`), `printJSONOrSummary`'s `map[string]any` check fails and always prints raw JSON.

Evidence:
- cli/cmd/lab.go:185-202
- GET `/api/project/{id}/lab/datasets/`

Execution flow:
Lists dataset manifests for the project.

Runtime verification:
Static-verified in `lab.go`; missing from `intelligence_phases_test.go`.

Limitations:
Always outputs raw JSON; lists datasets rather than individual `LabExperimentRun`s.

Missing components:
Summary table for dataset/run array + registration test.

Dependencies:
`LabDatasetsView`.

Recommended next action:
Add array summary formatter for `noir lab report`.

### S28 — CLI command: `noir fault` (`list|containers|inject|listen`) (discovered)

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Registered in `root.go:53` (`cli/cmd/fault.go:48-762`). Implements real Docker/Linux `tc netem`, `stress-ng`/Python/sh stress, container `stop`/`restart`, HTTP steady-state probing, automatic rollback, resilience scoring, and WebSocket log streaming (`fault listen`). **Caveat**: `fault inject` posts without `allow_offline=true`, so when `fault listen` daemon is inactive, backend rejects `POST /faults/` (`400 daemon_inactive`) and `fault.go:255` silently skips backend recording!

Evidence:
- cli/cmd/fault.go:48-762
- cli/internal/faults/experiment.go:1-850
- cli/internal/docker/manager.go:204-563
- backend/apps/projects/views.py:534-549

Execution flow:
Executes real Docker chaos experiments locally or listens as a polling daemon for queued UI faults.

Runtime verification:
Fault scoring unit tests pass (`cli/internal/faults/experiment_test.go`); `fault.go` command itself has no Go unit tests.

Limitations:
`fault inject` silently drops backend telemetry/report upload when daemon isn't running.

Missing components:
Pass `allow_offline=true` or warn user in `fault inject`, and add `fault_test.go`.

Dependencies:
Docker daemon, `iproute2`/`stress-ng`, backend `/faults/`.

Recommended next action:
Fix silent error suppression in `cli/cmd/fault.go:250-262`.

### S29 — CLI command: `noir analyze` (discovered)

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Registered in `root.go:47` (`cli/cmd/analyze.go:22-154`). Flag: `-p/--path`. Offline static architecture/stack/reliability analyzer via `cli/internal/lynx` (plus optional backend log/profile sync if connected+authed). Exits `1` on Lynx error.

Evidence:
- cli/cmd/analyze.go:22-154
- cli/internal/lynx/profiler.go:1-200
- cli/internal/lynx/profiler_test.go (3 tests)

Execution flow:
Walks files, applies weighted stack/framework scoring, detects Dockerfiles/tests, prints analysis, and optionally streams to backend.

Runtime verification:
Lynx engine passes 3 unit tests in `make -C cli test`.

Limitations:
No `--json` flag on `noir analyze`.

Missing components:
Add `--json` output flag.

Dependencies:
`cli/internal/lynx`.

Recommended next action:
Add `--json` flag for CI consumption.

### S30 — CLI command: `noir scan` (discovered)

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Registered in `root.go:46` (`cli/cmd/scan.go:21-106`). Flag: `-p/--path`. Runs `lynx.ProfileProject` + `detector.DiscoverProjectContainers` and syncs `/profile/` if connected+authed. Always exits `0`.

Evidence:
- cli/cmd/scan.go:21-106
- cli/internal/lynx/
- cli/internal/detector/docker_detector.go

Execution flow:
Scans workspace technologies and local Docker containers.

Runtime verification:
Lynx and detector packages pass Go tests in `make -C cli test`.

Limitations:
Always exits `0` even if Lynx falls back on error.

Missing components:
Non-zero exit on explicit scan failure + `--json` flag.

Dependencies:
`lynx`, `detector`.

Recommended next action:
Consider `--json` output.

### S31 — CLI command: `noir run` (discovered)

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Conventional software automation

Description:
Registered in `root.go:54` (`cli/cmd/run.go:21-280`). Flags: `-i/--image`, `-p/--port`, `-c/--cmd`. Requires connected project + Docker + detected tests. Builds Docker image, starts ephemeral container, runs tests inside container streaming logs to `/stream-logs/`, posts `/test-runs/`, cleans up container. **BUG**: omits `'status'` in `/test-runs/` payload (`L259-268`), storing failed runs as `status='passed'`!

Evidence:
- cli/cmd/run.go:21-280
- backend/apps/projects/views.py:240

Execution flow:
Containerized test execution with log streaming and cleanup.

Runtime verification:
Static-verified in `run.go`; no Go unit tests for `run.go`.

Limitations:
Missing `'status'` field in `POST /api/project/test-runs/` payload (`L259-268`); not wired to `TelemetryIngestView` or `JUnitImport`.

Missing components:
Send explicit `'status'` field and ingest structured telemetry.

Dependencies:
Docker daemon, backend `/stream-logs/` & `/test-runs/`.

Recommended next action:
Fix missing `'status'` field in `cli/cmd/run.go:259-268`.

### Category T — Frontend intelligence features

### T01 — AI regression draft interface

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`RegressionDraftReview.tsx` (mounted in `ChaosExperimentReportPage.tsx:1643`) and `RequirementsWorkspace.tsx` (mounted in `ProjectDetail.tsx:365`, `CompanyProjectDetail.tsx:357`, `AdminProjectDetailPage.tsx:559`) provide full draft creation and review UIs.

Evidence:
- frontend/src/components/RegressionDraftReview.tsx:1-194
- frontend/src/components/RequirementsWorkspace.tsx:1-155
- frontend/src/pages/ChaosExperimentReportPage.tsx:1643

Execution flow:
Calls `GET/POST/PATCH .../test-drafts/` with `'Content-Type': 'application/json'`.

Runtime verification:
TypeScript lint passed (`npm run lint`); not runtime-tested via Selenium E2E.

Limitations:
Omits `checkAndRefreshToken()` before `apiFetch`; no reject/regenerate button.

Missing components:
Call `checkAndRefreshToken()` and add Selenium/Playwright E2E tests.

Dependencies:
`RegressionDraftReview.tsx`, `RequirementsWorkspace.tsx`.

Recommended next action:
Add token refresh check in `apiFetch` globally.

### T02 — Regression draft editing

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`CriterionEditor` (`RegressionDraftReview.tsx:48-156`) provides inline editing of `setup`, `action`, `assertion`, `evidence_references`, and `open_questions` with optimistic-locking `409` conflict handling.

Evidence:
- frontend/src/components/RegressionDraftReview.tsx:48-156

Execution flow:
Tracks dirty state, submits `PATCH` with current `revision`, and offers discard/reopen on `409`.

Runtime verification:
TypeScript lint passed.

Limitations:
None in editor UI.

Missing components:
E2E UI test coverage.

Dependencies:
`TestDraftView.patch`.

Recommended next action:
Add browser E2E test for draft edit & `409` reload.

### T03 — Human approval interface

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`RegressionPilot.tsx` lets users map `fixture`/`field`/`expected`, preview rendered pytest code (`intent='preview'`), inspect SHA-256 `digest`, and approve (`intent='approve'`) or download the `.py` file.

Evidence:
- frontend/src/components/RegressionPilot.tsx:71-200

Execution flow:
Submits `POST .../pilot/` with `'Content-Type': 'application/json'`, validates JSON `expected`, and enables pytest file download after approval.

Runtime verification:
TypeScript lint passed.

Limitations:
Requires user to manually download `.py` file into local repo and run `noir regression`.

Missing components:
E2E UI test coverage.

Dependencies:
`RegressionPilotView`.

Recommended next action:
Add E2E test for preview -> approve -> download.

### T04 — AI failure analysis interface

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`ChaosExperimentReportPage.tsx`, `ChaosCollectiveReportPage.tsx`, `ProjectReportsPage.tsx`, `CaseHistory.tsx`, `IntelligenceStatusPanel.tsx`, and `RegressionPilot.tsx` display rule-based findings, root causes, uncertainties, and failure groups — **but** `ChaosExperimentReportPage` (`L573,621,1019`) and `ProjectReportsPage` (`L968`) inject hardcoded `8.15`/`8.0` fallback numbers when `baseline.mean_latency_ms` is null, and `Noir-Diagnose` does not exist.

Evidence:
- frontend/src/pages/ChaosExperimentReportPage.tsx:573-621,1019
- frontend/src/pages/ProjectReportsPage.tsx:968
- frontend/src/components/CaseHistory.tsx:1-174
- frontend/src/components/IntelligenceStatusPanel.tsx:1-144

Execution flow:
Renders findings, `root_cause_indicators`, `DecisionExplanation`, and failure groups from backend APIs.

Runtime verification:
TypeScript lint passed.

Limitations:
Hardcoded `8.15` latency fallback masks missing baselines in report UI.

Missing components:
Remove `8.15`/`8.0` fallback constants and display `'Unavailable'`.

Dependencies:
`chaos_reporting.py`, `CaseHistory.tsx`.

Recommended next action:
Remove `8.15`/`8.0` fallback numbers in `ChaosExperimentReportPage.tsx` and `ProjectReportsPage.tsx`.

### T05 — Run review history

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`IntelligenceStatusPanel.tsx` displays recent `ExecutionDecision`s from `/intelligence/status/`, `RegressionPilot.tsx` displays `insight`/`decision_record` history, and `ModelRegistryWorkspace.tsx` renders recent `AdaptiveDecisionRecord`s.

Evidence:
- frontend/src/components/IntelligenceStatusPanel.tsx:95-144
- frontend/src/components/RegressionPilot.tsx:163-195
- frontend/src/components/ModelRegistryWorkspace.tsx:240-290

Execution flow:
Fetches and renders persisted run reviews.

Runtime verification:
TypeScript lint passed.

Limitations:
`IntelligenceStatusPanel` lacks loading skeleton and shows max 5 recent decisions.

Missing components:
Loading skeleton and paginated decision history view.

Dependencies:
`IntelligenceEngineStatusView`, `RegressionPilotView`.

Recommended next action:
Add loading state and pagination link in `IntelligenceStatusPanel.tsx`.

### T06 — Execution decision explanations

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`IntelligenceStatusPanel.tsx` and `RegressionPilot.tsx` render `decision`, `decision_reason`, `triggered_policy`, `remaining_budget`, `observed_facts`, `suspected_causes`, `uncertainties`, and `next_checks`.

Evidence:
- frontend/src/components/IntelligenceStatusPanel.tsx:100-135
- frontend/src/components/RegressionPilot.tsx:170-195

Execution flow:
Renders structured explanation arrays from backend decision payloads.

Runtime verification:
TypeScript lint passed.

Limitations:
`ModelRegistryWorkspace.tsx` does not expand `AdaptiveDecisionRecord.explanation` details.

Missing components:
Expandable `AdaptiveDecisionRecord` explanation details.

Dependencies:
`ExecutionDecision`, `AdaptiveDecisionRecord`.

Recommended next action:
Expose `AdaptiveDecisionRecord` probabilities & explanations in `CampaignWorkspace` / `ModelRegistryWorkspace`.

### T07 — Failure probability visualization

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Classical machine learning

Description:
`ModelRegistryWorkspace.tsx` renders `AdaptivePoliciesView.recent_decisions` including `p_immediate_failure` (`L255-275`) as text badges/rows, **but** there is no failure-probability trend chart, calibration curve (reliability diagram), or per-campaign risk gauge.

Evidence:
- frontend/src/components/ModelRegistryWorkspace.tsx:255-285

Execution flow:
Displays raw probability text in decision list.

Runtime verification:
TypeScript lint passed.

Limitations:
No Recharts probability curve or reliability calibration plot.

Missing components:
Calibration curve & risk trajectory charts.

Dependencies:
`Recharts`, `ModelRegistryWorkspace.tsx`.

Recommended next action:
Add failure-probability and calibration charts in `ModelRegistryWorkspace.tsx`.

### T08 — Anomaly detection dashboard

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Classical machine learning

Description:
`AnomalyWorkspace.tsx` displays `baselineCount`, `events.length`, severity badges, `anomaly_type`, `status`, and `occurrence_count` on `ProjectAnalyticsPage.tsx` — **but** has no charts, no `explanation` metric drill-down, no error banner, and broken action POST buttons (`T09`).

Evidence:
- frontend/src/components/AnomalyWorkspace.tsx:1-132
- frontend/src/pages/ProjectAnalyticsPage.tsx:150

Execution flow:
Polls `GET /api/project/:id/ml/anomalies/`.

Runtime verification:
TypeScript lint passed.

Limitations:
Missing charts, missing baseline comparison modal, missing error handling, and broken `POST` headers.

Missing components:
Fix `POST` `Content-Type` header, add error alert, and render `stat_findings` + baseline bounds.

Dependencies:
`AnomalyWorkspace.tsx`.

Recommended next action:
Fix `AnomalyWorkspace.tsx` headers and add `stat_findings` details.

### T09 — Anomaly event management

Implementation status: BROKEN
Verification status: STATIC_VERIFIED
Maturity level: L1
Intelligence type: Conventional software automation

Description:
`AnomalyWorkspace.tsx` renders `Acknowledge`, `Resolve`, and `Dismiss` buttons (`L42-50, 90-125`), **but** `handleAction` omits `'Content-Type': 'application/json'` in `apiFetch`, causing DRF to reject all browser clicks with HTTP `415 Unsupported Media Type` and silently ignore the failure.

Evidence:
- frontend/src/components/AnomalyWorkspace.tsx:42-50 (`handleAction`)
- frontend/src/utils/api.ts:106-117

Execution flow:
Calls `POST /api/project/:id/ml/anomalies/:eventId/action/` with `body: JSON.stringify({ action })` and no `Content-Type` header.

Runtime verification:
Confirmed broken via static inspection of `AnomalyWorkspace.tsx:43-46`, `api.ts:106-117`, and `settings.py:111` (DRF `JSONParser`).

Limitations:
Browser buttons fail silently with HTTP 415.

Missing components:
Add `headers: { 'Content-Type': 'application/json' }` and UI error banner in `AnomalyWorkspace.tsx`.

Dependencies:
`AnomalyEventActionView`, `AnomalyWorkspace.tsx`.

Recommended next action:
Fix `Content-Type` header in `AnomalyWorkspace.tsx:43-46`.

### T10 — Intelligent test recommendations

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`PullRequestTests.tsx` (mounted on `ProjectAnalyticsPage.tsx:153`) displays PR test selection history, `changed_files`, `selected_test_ids`, `rationale`, `explanation`, `estimated_runtime_saved_percent`, `missed_failures`, and expandable flaky candidate status.

Evidence:
- frontend/src/components/PullRequestTests.tsx:1-135
- frontend/src/pages/ProjectAnalyticsPage.tsx:153

Execution flow:
Fetches `GET /api/project/:id/test-selection/` and optionally `.../case-history/candidates/`.

Runtime verification:
TypeScript lint passed.

Limitations:
`Recommendation` child fetch (`L55-56`) omits `.ok` check and `.catch()`.

Missing components:
Error handling in `Recommendation` child component.

Dependencies:
`PullRequestTests.tsx`.

Recommended next action:
Add error handling for `candidates` fetch in `PullRequestTests.tsx`.

### T11 — Experiment recommendations

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
`FaultInjectionPanel.tsx` (`Suggest next experiment` button) calls `POST /api/project/:id/experiment-recommendations/`, displays ranked coverage-gap & recovery-gap proposals with `rationale` and `expected_signal`, and lets the user pre-fill the fault injection form (without auto-queuing).

Evidence:
- frontend/src/components/FaultInjectionPanel.tsx:850-940
- POST `/api/project/:id/experiment-recommendations/`

Execution flow:
Renders proposals and populates form inputs upon user selection.

Runtime verification:
TypeScript lint passed.

Limitations:
`FaultInjectionPanel.tsx` `fetchFaults` logs errors to console without a UI banner.

Missing components:
UI error alert for history fetch failures.

Dependencies:
`ExperimentRecommendationsView`, `FaultInjectionPanel.tsx`.

Recommended next action:
Surface `fetchFaults` error banner cleanly.

### T12 — Campaign creation and management

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`CampaignWorkspace.tsx` (mounted in `ProjectDetail.tsx:366` and `CompanyProjectDetail.tsx:358`) implements campaign creation from approved tests, `Validate`, `Start`, `Pause`, `Resume`, `Cancel`, `Emergency Stop`, and WebSocket live refresh — **but** cannot select `execution_mode` or `adaptive_policy` (only deterministic `CampaignCreateSerializer` fields are exposed).

Evidence:
- frontend/src/components/CampaignWorkspace.tsx:1-662
- frontend/src/pages/ProjectDetail.tsx:366
- frontend/src/pages/CompanyProjectDetail.tsx:358

Execution flow:
Uses `'Content-Type': 'application/json'` properly on `POST` calls and manages campaign lifecycle controls.

Runtime verification:
TypeScript lint passed.

Limitations:
No UI controls to select `execution_mode` (`ML_ADAPTIVE`/`STATISTICAL_ADAPTIVE`) or `adaptive_policy`.

Missing components:
Policy & mode selector once `CampaignCreateSerializer` supports them.

Dependencies:
`CampaignWorkspace.tsx`, `apps.campaigns`.

Recommended next action:
Add `execution_mode` / `adaptive_policy` selector to `CampaignWorkspace.tsx`.

### T13 — Campaign progress visualization

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`CampaignWorkspace.tsx` renders campaign status badges, attempt budget progress (`attempts_completed / max_total_attempts`), test item counts, attempt ledger, and live `CampaignEvent` log via WebSocket.

Evidence:
- frontend/src/components/CampaignWorkspace.tsx:430-662

Execution flow:
Subscribes to `WS /ws/project/:code/?token=...` for live updates and loads attempts/events/report.

Runtime verification:
TypeScript lint passed.

Limitations:
No progress chart over time.

Missing components:
Optional timeline chart.

Dependencies:
`CampaignWorkspace.tsx`.

Recommended next action:
Keep WebSocket error/reconnect indicator visible.

### T14 — Campaign evidence visualization

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`CampaignWorkspace.tsx` displays `CampaignReport` (`summary`, `budget_utilization`, `cleanup_status`, `tests_executed` vs `tests_not_executed`, `remaining_uncertainties`, `execution_records`) and attempt-level details.

Evidence:
- frontend/src/components/CampaignWorkspace.tsx:520-662

Execution flow:
Fetches `/campaigns/:cid/report/`, `/attempts/`, and `/events/`.

Runtime verification:
TypeScript lint passed.

Limitations:
Because backend `campaigns/reporting.py:122-123` hardcodes `engine_mode` and `ml_model_available: false`, UI shows deterministic mode even if `AdaptivePolicy` was active.

Missing components:
Fix backend `campaigns/reporting.py` and render `AdaptiveDecisionRecord` probabilities inline.

Dependencies:
`CampaignWorkspace.tsx`, `CampaignReport`.

Recommended next action:
Display per-attempt `p_immediate_failure` when adaptive policy is active.

### T15 — Breakpoint campaign visualization

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
Zero frontend UI exists for `POST /api/project/<id>/lab/breakpoint/` or visualizing `boundary_found`, `steps` latency curves, or `requires_combination_in_trials` controls.

Evidence:
- frontend/src/components/NoirLabWorkspace.tsx:1-226 (no breakpoint API or UI)

Execution flow:
Inspected all components in `frontend/src/`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Breakpoint campaigns are CLI/API-only; UI shows them only as raw `TestRun.logs` text.

Missing components:
Breakpoint runner form + Recharts latency curve + control comparison table in `NoirLabWorkspace.tsx`.

Dependencies:
`LabBreakpointView`, `NoirLabWorkspace.tsx`.

Recommended next action:
Build a Breakpoint Discovery panel inside `NoirLabWorkspace.tsx`.

### T16 — Combined fault visualization

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No frontend visualization compares CPU-only, delay-only, and combined fault results or renders `requires_combination_in_trials`.

Evidence:
- frontend/src/components/NoirLabWorkspace.tsx
- frontend/src/components/FaultInjectionPanel.tsx

Execution flow:
Inspected `frontend/src/`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Users cannot visually compare single vs combined fault behavior.

Missing components:
3-bar comparison chart (`CPU-only`, `Delay-only`, `Combined`) in `NoirLabWorkspace.tsx`.

Dependencies:
`Recharts`, `LabBreakpointView`.

Recommended next action:
Include combined vs single-fault control visualization in the Breakpoint panel.

### T17 — Dataset management interface

Implementation status: BROKEN
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Supporting ML infrastructure

Description:
`NoirLabWorkspace.tsx` lists `LabDatasetVersion`s (`GET`) and `TelemetryWorkspace.tsx` exports `TelemetryDatasetExport` (`POST` with proper `Content-Type`), **but** `NoirLabWorkspace.tsx`'s `Run Smoke Matrix` (`L82-85`) and `Build Dataset` (`L105-108`) omit `'Content-Type': 'application/json'` (DRF HTTP `415`), and it lacks `development`/`extended` profile selectors, dataset `Validate`, and Lab `Export` buttons.

Evidence:
- frontend/src/components/NoirLabWorkspace.tsx:77-226
- frontend/src/components/TelemetryWorkspace.tsx:180-398

Execution flow:
`TelemetryWorkspace.tsx` POST works; `NoirLabWorkspace.tsx` POSTs fail with 415.

Runtime verification:
TypeScript lint passed; `NoirLabWorkspace.tsx` missing `Content-Type` confirmed statically.

Limitations:
Broken POST headers in `NoirLabWorkspace.tsx`; missing Lab dataset validate/export actions.

Missing components:
Fix `'Content-Type': 'application/json'` in `NoirLabWorkspace.tsx` and add profile/validate/export UI.

Dependencies:
`NoirLabWorkspace.tsx`, `TelemetryWorkspace.tsx`.

Recommended next action:
Fix `NoirLabWorkspace.tsx:82-85,105-108` headers.

### T18 — Model training interface

Implementation status: BROKEN
Verification status: STATIC_VERIFIED
Maturity level: L1
Intelligence type: Classical machine learning

Description:
`ModelRegistryWorkspace.tsx` has `Train Noir-Predict` and `Train Noir-Detect` buttons (`trainModel`, `L75-97`), **but** omits `'Content-Type': 'application/json'` in `apiFetch` (`L80-83`), causing DRF HTTP `415` in browsers, and lacks dataset/hyperparameter selectors.

Evidence:
- frontend/src/components/ModelRegistryWorkspace.tsx:75-97,150-185
- frontend/src/utils/api.ts:106-117

Execution flow:
Sends `body: JSON.stringify({ capability })` without `Content-Type`.

Runtime verification:
Confirmed broken via static inspection of `ModelRegistryWorkspace.tsx:80-83` + `api.ts:106-117`.

Limitations:
Browser clicks fail with HTTP 415; cannot pick `dataset_id` or `contamination`.

Missing components:
Add `'Content-Type': 'application/json'` and dataset selector.

Dependencies:
`ModelTrainView`, `ModelRegistryWorkspace.tsx`.

Recommended next action:
Fix `Content-Type` header in `ModelRegistryWorkspace.tsx`.

### T19 — Model registry interface

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Conventional software automation

Description:
`ModelRegistryWorkspace.tsx` renders registered models (`version_label`, `algorithm`, `lifecycle_state`, `is_champion`, key metrics) and `AdaptivePolicy`s via `GET`, **but** lacks initial loading state, dataset lineage, audit trail (`ModelPromotionEvent`), and working action buttons (`T18`/`T21`).

Evidence:
- frontend/src/components/ModelRegistryWorkspace.tsx:1-290

Execution flow:
Fetches `GET /ml/models/` and `GET /ml/policies/` on mount.

Runtime verification:
TypeScript lint passed.

Limitations:
No loading indicator; mutating buttons broken (`415`); missing `ModelDetailView` drill-down.

Missing components:
Add loading skeleton, fix POST headers, add model detail/event modal.

Dependencies:
`ModelRegistryWorkspace.tsx`.

Recommended next action:
Fix headers and add loading + detail modal in `ModelRegistryWorkspace.tsx`.

### T20 — Model evaluation dashboard

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Classical machine learning

Description:
`ModelRegistryWorkspace.tsx` shows inline metric snippets (`brier`, `roc_auc`, `recall`, `fpr`) and `AdaptiveSimulationResult` savings %, **but** lacks baseline comparison tables, `unseen_variant_metrics`, calibration curves, and `Run Simulation` (`L127-130`) fails with HTTP 415 due to missing `Content-Type`.

Evidence:
- frontend/src/components/ModelRegistryWorkspace.tsx:122-143,200-290

Execution flow:
Renders compact metric cards per model and simulation.

Runtime verification:
TypeScript lint passed.

Limitations:
Broken `Run Simulation` POST header; no visual baseline comparison or ROC/calibration charts.

Missing components:
Fix `Content-Type` header and add baseline comparison + calibration charts.

Dependencies:
`ModelRegistryWorkspace.tsx`, `Recharts`.

Recommended next action:
Fix `ModelRegistryWorkspace.tsx:127-130` and expand evaluation charts.

### T21 — Model approval and deployment interface

Implementation status: BROKEN
Verification status: STATIC_VERIFIED
Maturity level: L1
Intelligence type: Conventional software automation

Description:
`ModelRegistryWorkspace.tsx` renders `Approve`, `Shadow`, `Deploy`, and `Quarantine` buttons (`L210-238`), **but** `transitionModel` (`L104-107`) omits `'Content-Type': 'application/json'`, resulting in DRF HTTP `415` on every browser click.

Evidence:
- frontend/src/components/ModelRegistryWorkspace.tsx:99-120,210-238
- frontend/src/utils/api.ts:106-117

Execution flow:
Calls `POST /ml/models/:id/transition/` without `Content-Type`.

Runtime verification:
Confirmed broken via static inspection of `ModelRegistryWorkspace.tsx:104-107` + `api.ts:106-117`.

Limitations:
All model approval/deployment/quarantine actions fail in browser.

Missing components:
Add `'Content-Type': 'application/json'` and `checkAndRefreshToken()`.

Dependencies:
`ModelTransitionView`, `ModelRegistryWorkspace.tsx`.

Recommended next action:
Fix `Content-Type` header in `ModelRegistryWorkspace.tsx:104-107`.

### T22 — Drift monitoring interface

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No frontend UI renders `ModelDriftReport`s, PSI/KS feature scores, or triggers `POST /ml/models/<id>/monitor/`.

Evidence:
- frontend/src/components/ModelRegistryWorkspace.tsx:1-290

Execution flow:
Inspected `ModelRegistryWorkspace.tsx` and `ProjectAnalyticsPage.tsx`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Monitoring is CLI/API-only.

Missing components:
Drift monitoring panel + PSI bar chart + `Monitor` trigger button in `ModelRegistryWorkspace.tsx`.

Dependencies:
`ModelMonitoringView`, `ModelRegistryWorkspace.tsx`.

Recommended next action:
Add drift monitoring panel to `ModelRegistryWorkspace.tsx`.

### T23 — Model comparison interface

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No frontend UI calls `POST /ml/models/compare/` or compares challenger vs champion metrics side-by-side.

Evidence:
- frontend/src/components/ModelRegistryWorkspace.tsx:1-290

Execution flow:
Inspected `ModelRegistryWorkspace.tsx`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Model comparison is CLI/API-only.

Missing components:
Challenger-vs-champion comparison modal/table in `ModelRegistryWorkspace.tsx`.

Dependencies:
`ModelCompareView`, `ModelRegistryWorkspace.tsx`.

Recommended next action:
Add challenger comparison modal to `ModelRegistryWorkspace.tsx`.

### T24 — Model rollback and quarantine interface

Implementation status: BROKEN
Verification status: STATIC_VERIFIED
Maturity level: L1
Intelligence type: Conventional software automation

Description:
Rollback has **no** frontend button or API call anywhere (`POST /ml/models/rollback/` is unused in `frontend/src/`), and the `Quarantine` button (`ModelRegistryWorkspace.tsx:104-107`) fails with HTTP `415` due to missing `Content-Type: application/json`.

Evidence:
- frontend/src/components/ModelRegistryWorkspace.tsx:99-120,225-235

Execution flow:
Quarantine button sends `text/plain`; Rollback button does not exist.

Runtime verification:
Confirmed by static inspection.

Limitations:
Neither quarantine nor rollback works in the web UI.

Missing components:
Fix `Content-Type` header for Quarantine and add Rollback button calling `/ml/models/rollback/`.

Dependencies:
`ModelTransitionView`, `ModelRollbackView`, `ModelRegistryWorkspace.tsx`.

Recommended next action:
Fix `ModelRegistryWorkspace.tsx` headers and add Rollback control.

### T25 — Reliability intelligence dashboard

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`ProjectAnalyticsPage.tsx` integrates 7 intelligence workspaces (`IntelligenceStatusPanel`, `NoirLabWorkspace`, `ModelRegistryWorkspace`, `AnomalyWorkspace`, `TelemetryWorkspace`, `CaseHistory`, `PullRequestTests`) + `TestHistoryAnalytics`, while `ProjectDetail.tsx` integrates `RequirementsWorkspace`, `CampaignWorkspace`, and `FaultInjectionPanel`. **However**, `ProjectAnalyticsPage` creates a synthetic fallback project on API error (`L65-74`) and 3 child workspaces have broken POST headers (`T09`/`T17`/`T18`/`T21`).

Evidence:
- frontend/src/pages/ProjectAnalyticsPage.tsx:65-74,147-156
- frontend/src/pages/ProjectDetail.tsx:365-366,624

Execution flow:
Mounts all major workspaces for developer/company views (`AdminProjectDetailPage` mounts `CaseHistory` & `RequirementsWorkspace` only).

Runtime verification:
TypeScript lint passed.

Limitations:
Broken `POST` headers in 3 workspaces, synthetic fallback on `ProjectAnalyticsPage` error, and `CompanyProjectDetail` renders mock project on API failure without `setError` (`L136-172`).

Missing components:
Fix broken POST headers, remove synthetic project fallbacks on errors, and expose all workspaces cleanly.

Dependencies:
`ProjectAnalyticsPage.tsx`, `ProjectDetail.tsx`, `CompanyProjectDetail.tsx`.

Recommended next action:
Fix `apiFetch` JSON Content-Type default or component headers, and remove silent mock fallbacks.

### T26 — Loading, empty and error states

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Most components (`CampaignWorkspace`, `CaseHistory`, `TelemetryWorkspace`, `RegressionDraftReview`, `RegressionPilot`, `RequirementsWorkspace`, `PullRequestTests`) implement clear loading/empty/error states, **but** `AnomalyWorkspace` has no error alert, `ModelRegistryWorkspace` & `IntelligenceStatusPanel` have no initial loading state, and `AdminDashboard`/`AdminManageUsers`/`CompanyProjectDetail` fall back to hardcoded mock data on API errors.

Evidence:
- frontend/src/components/AnomalyWorkspace.tsx
- frontend/src/components/ModelRegistryWorkspace.tsx
- frontend/src/components/IntelligenceStatusPanel.tsx
- frontend/src/pages/AdminDashboard.tsx:30-47,110-137
- frontend/src/pages/AdminManageUsers.tsx:10-53,116-129
- frontend/src/pages/CompanyProjectDetail.tsx:136-172

Execution flow:
Audited all 17 components and key pages.

Runtime verification:
Confirmed by static inspection.

Limitations:
Silent mock data fallbacks on Admin/Company pages and missing error states in `AnomalyWorkspace` / `FaultInjectionPanel` history.

Missing components:
Remove `DEMO_*`/`fallbackUsers` hardcoded fallbacks and add uniform loading/error states across all components.

Dependencies:
Frontend pages & components.

Recommended next action:
Replace hardcoded error fallbacks with explicit error banners and retry actions.

### T27 — Actual API connectivity instead of mock data

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
All 17 intelligence components connect to real backend REST/WebSocket APIs with zero mocked API payloads; **however**, `AdminDashboard.tsx` (`DEMO_USERS`/`DEMO_COMPANIES`/`DEMO_PROJECTS`), `AdminManageUsers.tsx` (`fallbackUsers`), `CompanyProjectDetail.tsx` (`L136-172`), `ProjectAnalyticsPage.tsx` (`L65-74`), and `ChaosExperimentReportPage.tsx` (`8.15`/`8.0` fallbacks) still fall back to hardcoded mock data on failure/null.

Evidence:
- frontend/src/pages/AdminDashboard.tsx:30-47,110-137
- frontend/src/pages/AdminManageUsers.tsx:10-53,116-129
- frontend/src/pages/CompanyProjectDetail.tsx:136-172
- frontend/src/pages/ProjectAnalyticsPage.tsx:65-74
- frontend/src/pages/ChaosExperimentReportPage.tsx:573-621,1019

Execution flow:
Intelligence components use live APIs; legacy page error handlers silently inject fake objects.

Runtime verification:
Confirmed by static inspection.

Limitations:
Error-path mock fallbacks mislead users when API calls fail (and `AdminManageUsers` also embeds a hardcoded personal username/email in `fallbackUsers`).

Missing components:
Delete all hardcoded mock fallbacks from production React pages.

Dependencies:
`frontend/src/pages/`.

Recommended next action:
Remove `DEMO_*` / `fallbackUsers` / synthetic project error fallbacks immediately.

### T28 — Project-specific access control

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Backend enforces `get_project_with_permission()` on every project-scoped intelligence/ML/lab/campaign/telemetry endpoint (403 on unauthorized users), while frontend enforces role-isolated routes via `<ProtectedRoute>` (`developerOnly`, `companyOnly`, `adminOnly`). Note: several intelligence components omit `checkAndRefreshToken()` before `apiFetch`.

Evidence:
- backend/apps/projects/views.py:17-47 (`get_project_with_permission`)
- frontend/src/components/ProtectedRoute.tsx:1-77
- frontend/src/App.tsx:130-628

Execution flow:
Backend enforces strict project RBAC regardless of frontend state; frontend routes isolate role prefixes.

Runtime verification:
Backend 403 enforcement verified across all apps in `manage.py test apps`; frontend route guards verified statically.

Limitations:
Frontend `ProtectedRoute` uses `localStorage.getItem('user_role')` client-side; `apiFetch` doesn't auto-refresh expired 30m tokens.

Missing components:
Auto-refresh 401 tokens inside `apiFetch`.

Dependencies:
`get_project_with_permission`, `ProtectedRoute.tsx`.

Recommended next action:
Add single-flight 401 token refresh & retry to `apiFetch`.

### Category U — Real-world reliability and production integration

### U01 — Intelligence features operating against real applications

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Hybrid (rule-based + ML + automation)

Description:
Deterministic workflows (fault injection + chaos reporting, regression draft/approval/loop, JUnit flaky detection, PR test selection, `TestingCampaign` orchestration, `AnomalyDetector` campaign hooks, `TelemetryIngestionPipeline`) operate on real project workspaces and Docker containers — **however**, `Noir-Predict` & `Noir-Detect` are trained exclusively on synthetic Noir Lab datasets, and `breakpoint_campaign.py` (`Noir-Explore`) runs only on the in-process Python shop fixture.

Evidence:
- cli/cmd/fault.go
- cli/cmd/regression.go
- cli/cmd/campaign.go
- backend/apps/campaigns/coordinator.py:849-923
- backend/apps/ml_models/predict_pipeline.py (Lab dataset only)
- noir-lab/breakpoint_campaign.py (Lab fixture only)

Execution flow:
Real applications can use chaos injection, regression pilot, campaigns, telemetry ingest, and PR selection, while ML models used in campaigns remain Lab-trained.

Runtime verification:
CLI+backend workflow unit tests pass (`164` backend, `25` Go); live end-to-end real-app ML benchmarking not yet performed.

Limitations:
No real-app training pipeline for `Noir-Predict`/`Noir-Detect`, no real-app breakpoint search, and `Noir-Diagnose`/`Noir-Plan` ML models are absent.

Missing components:
Train/validate ML models on real-application telemetry and port breakpoint discovery to Docker targets.

Dependencies:
Docker, `cli`, `backend`.

Recommended next action:
Run multi-app real-world validation benchmark and enable `TelemetryDatasetExport` model training.

### U02 — Dockerized application integration

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`cli/internal/detector/docker_detector.go` parses `docker-compose.yml`/`Dockerfile`s and correlates `docker ps -a`, `cli/internal/docker/manager.go` manages container lifecycle/exec/network sidecars, and `noir run` builds & runs tests inside containers.

Evidence:
- cli/internal/detector/docker_detector.go:1-395
- cli/internal/docker/manager.go:1-563
- cli/cmd/run.go:21-280

Execution flow:
Discovers project containers via `noir scan`/`sync`/`fault containers` and injects faults via `noir fault`.

Runtime verification:
Docker daemon `29.9.2` verified running on host; container discovery/exec tested statically (destructive container tests not run during audit).

Limitations:
`noir regression` and `noir campaign run` execute pytest on the host rather than inside Docker containers.

Missing components:
Containerized pytest runner for `noir regression` / `noir campaign run`.

Dependencies:
Docker Engine, `docker` CLI.

Recommended next action:
Add `--container` / sandboxed Docker mode to `noir regression` and `noir campaign run`.

### U03 — Real network fault injection

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`cli/internal/faults/executors/network.go` + `cli/internal/docker/manager.go:365-487` inject real Linux `tc qdisc ... netem delay` and `loss` inside target containers (via `docker exec --privileged` or `gaiadocker/iproute2` / `alpine` sidecar sharing `--net=container:<name>`) with guaranteed `tc qdisc del` rollback.

Evidence:
- cli/internal/faults/executors/network.go:1-262
- cli/internal/docker/manager.go:365-487

Execution flow:
Supports `network_delay` (`latency_ms`, `jitter_ms`) and `network_loss` (`loss_percent`) on real Docker containers.

Runtime verification:
Static-verified in Go source (destructive live `tc netem` fault execution intentionally skipped per audit rules).

Limitations:
Sidecar fallback pulls `gaiadocker/iproute2` / `alpine` from internet if target lacks `tc`; `breakpoint_campaign.py` does NOT use this executor (uses in-process sleep).

Missing components:
Integration test against ephemeral testcontainer and connection to `TestingCampaign` / `Noir-Explore`.

Dependencies:
Docker daemon, Linux `iproute2` / `NET_ADMIN`.

Recommended next action:
Run non-destructive integration check against `noir-lab` Docker compose containers.

### U04 — Real resource pressure injection

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`cli/internal/faults/executors/stress.go` + `cli/internal/docker/manager.go:489-563` inject real CPU stress (`stress-ng`, `stress`, Python `multiprocessing`, or shell burn) and memory pressure (`stress-ng --vm`, Python `bytearray`, or `/dev/shm` `head -c`) with `pkill -9` and temp-file cleanup rollback.

Evidence:
- cli/internal/faults/executors/stress.go:1-256
- cli/internal/docker/manager.go:489-563

Execution flow:
Probes available tooling inside container and executes bounded-duration stress + rollback.

Runtime verification:
Static-verified in Go source (destructive live stress execution skipped per audit rules).

Limitations:
Uses in-container tools rather than cgroup v2 API directly; no integration with `TestingCampaign` automated fault dispatch.

Missing components:
Automated fault dispatch during `noir campaign run`.

Dependencies:
Docker daemon, container utilities.

Recommended next action:
Wire `cli/internal/faults` into `noir campaign run`.

### U05 — Real dependency failure injection

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
Real Docker fault catalog (`cli/internal/faults/registry.go`) supports only infrastructure-level container `stop`, `restart`, `network_delay`, `network_loss`, `cpu_stress`, and `memory_stress` — there is no real proxy/fault-injector for DB query errors, HTTP 503 dependency mocking, DNS poisoning, or cache unavailability outside `noir-lab/applications/shop_service.py`.

Evidence:
- cli/internal/faults/registry.go:17-68 (6 executors only)
- noir-lab/scenarios/library.py (`db_connection_interruption`, `cache_unavailable` are Lab-only)

Execution flow:
Inspected `cli/internal/faults/` and `noir-lab/`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Dependency-level fault scenarios from Noir Lab cannot be injected into real external applications (only container-wide network/stop faults).

Missing components:
Sidecar HTTP/TCP proxy fault injector (Toxiproxy-style) or DNS/iptables target-port filtering.

Dependencies:
`cli/internal/faults/`, Docker.

Recommended next action:
Add port/destination-filtered `tc` or lightweight Go TCP/HTTP fault proxy for dependency-level faults.

### U06 — Real application telemetry collection

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Supporting ML infrastructure

Description:
`cli/internal/telemetry/collector.go` collects real `execution_duration_ms`, `runner_memory_mb`, and `/proc/meminfo`, `cli/internal/faults/experiment.go` collects real HTTP `GET` probe latencies, and `apps/telemetry/otel.py` accepts real OTLP spans/metrics/logs — **but** Go CLI marks `target_cpu_percent` `UNAVAILABLE` and does not collect target container `docker stats` or auto-attach OTel collectors during `noir test`/`regression`/`campaign`.

Evidence:
- cli/internal/telemetry/collector.go:50-100
- cli/internal/faults/experiment.go:180-320
- backend/apps/telemetry/otel.py:1-137

Execution flow:
Collects runner and HTTP probe metrics; relies on external push for target OTel metrics.

Runtime verification:
Passed in `collector_test.go` and `telemetry/tests.py`.

Limitations:
Missing real target container CPU/memory/IO stats during `noir regression` / `noir campaign`.

Missing components:
`docker stats` telemetry sampler in `cli/internal/telemetry`.

Dependencies:
`cli/internal/telemetry`, `cli/internal/docker`.

Recommended next action:
Sample `docker stats` during `noir fault`, `noir run`, and `noir campaign`.

### U07 — Actual latency measurement

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`cli/internal/faults/experiment.go` (`ChaosProbe.Probe`) and `noir-lab/workloads/generator.py` measure actual wall-clock HTTP request latency (`time.Since` / `time.perf_counter`), **whereas** `noir-lab/breakpoint_campaign.py` reads the synthetic formula float from `shop_service.py` without measuring wall-clock or HTTP latency.

Evidence:
- cli/internal/faults/experiment.go:180-250
- noir-lab/workloads/generator.py:30-75
- noir-lab/breakpoint_campaign.py:28-30

Execution flow:
HTTP probes measure real round-trip latency; breakpoint runner reads modeled dependency float.

Runtime verification:
Passed in `experiment_test.go` and `lab/tests.py`.

Limitations:
`breakpoint_campaign.py` does not measure actual HTTP latency.

Missing components:
Real HTTP probing mode in `breakpoint_campaign.py`.

Dependencies:
`net/http`, `urllib`.

Recommended next action:
Keep real HTTP vs modeled formula distinction explicit.

### U08 — Percentile-based latency measurements

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Statistical prediction

Description:
`cli/internal/faults/experiment.go`, `chaos_reporting.py` (`MetricsAggregator`), and `telemetry/pipeline.py` compute sample-gated `p50`, `p95` (`n >= 10`), and `p99` (`n >= 20`) latency percentiles (returning `None` instead of fabricating percentiles below sample gates).

Evidence:
- cli/internal/faults/experiment.go:470-550 (`computeDistribution`)
- backend/apps/projects/chaos_reporting.py:45-189
- backend/apps/telemetry/pipeline.py:220-260

Execution flow:
Computes linear-interpolated or nearest-rank percentiles gated by minimum sample thresholds.

Runtime verification:
Passed in `experiment_test.go`, `test_measurement_invariants.py`, `telemetry/tests.py`.

Limitations:
Not used in `breakpoint_campaign.py` (which uses 2-trial mean) or `ANOMALY_FEATURE_KEYS` (which uses `current_mean_latency_ms`).

Missing components:
Use `p95` in `breakpoint_campaign` traffic windows and `Noir-Detect`.

Dependencies:
`MetricsAggregator`, `computeDistribution`.

Recommended next action:
Propagate `p95_latency_ms` into `AnomalyDetector` and breakpoint criteria.

### U09 — Traffic-window-based reliability analysis

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Statistical prediction

Description:
`ObservationWindowRecord` (`apps/telemetry/models.py:63-93`) and `ChaosExperiment` phase aggregation (`baseline`, `during_fault`, `recovery`, `post_recovery`) analyze windowed telemetry (`completeness='complete'|'partial'|'unavailable'`), **but** `breakpoint_campaign.py` runs single probes instead of traffic windows and no continuous production traffic-window watcher exists.

Evidence:
- backend/apps/telemetry/models.py:63-93 (`ObservationWindowRecord`)
- backend/apps/telemetry/pipeline.py:200-310
- backend/apps/projects/chaos_reporting.py:45-327

Execution flow:
Aggregates observations by phase window when ingested.

Runtime verification:
Passed in `telemetry/tests.py` and `test_measurement_engine.py` (`dev.sqlite3` has 666 `ObservationWindowRecord`s).

Limitations:
No continuous background traffic-window monitor for live production services.

Missing components:
Continuous window aggregator or Prometheus/OTel puller.

Dependencies:
`ObservationWindowRecord`.

Recommended next action:
Add traffic-window support to `breakpoint_campaign.py`.

### U10 — Application health monitoring

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Active HTTP probe health checks run during `noir fault` (`ChaosProbe.Probe`), `LabExperimentRunner`, and backend `/api/health/?deep=1` — **but** there is no continuous background uptime/health monitor watching user applications between experiments.

Evidence:
- cli/internal/faults/experiment.go:180-250
- backend/backend/urls.py:13-35 (`/api/health/`)

Execution flow:
Health probes run only while an experiment or health check is active.

Runtime verification:
Passed in `experiment_test.go`.

Limitations:
No continuous synthetic probe scheduler.

Missing components:
Optional background probe daemon or external monitor ingestion.

Dependencies:
`ChaosProbe`.

Recommended next action:
Document clearly that health probing is experiment-scoped.

### U11 — Integration with application observability systems

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Supporting ML infrastructure

Description:
`apps/telemetry/otel.py` implements OTLP JSON normalization (`resourceSpans`, `resourceMetrics`, `resourceLogs`) inside `POST /api/project/<id>/telemetry/ingest/`, **but** there is no Prometheus scraper, Datadog/Grafana/Jaeger connector, or OTLP gRPC/HTTP standard collector endpoint (`/v1/traces`, `/v1/metrics`, `/v1/logs`).

Evidence:
- backend/apps/telemetry/otel.py:1-137 (`normalize_otel_payload`)
- backend/apps/telemetry/views.py:43-85 (`TelemetryIngestView`)

Execution flow:
Accepts `otel` JSON payloads wrapped in Noir's `POST /telemetry/ingest/` contract.

Runtime verification:
Passed in `telemetry/tests.py`.

Limitations:
Does not expose standard OTLP HTTP `/v1/traces` etc. or integrate with Prometheus/Grafana/Datadog.

Missing components:
Standard OTLP receiver endpoints or Prometheus query adapter.

Dependencies:
`otel.py`, `TelemetryIngestView`.

Recommended next action:
Add standard `/v1/traces` / `/v1/metrics` OTLP adapters or Prometheus pull connector.

### U12 — Distributed tracing integration

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Supporting ML infrastructure

Description:
`StructuredLogEvent` stores `trace_id` and `span_id`, and `otel.py` parses OTLP `resourceSpans` into `trace_span_duration_ms` observations and `otel_span_error` logs, **but** no service-dependency graph, span-tree viewer, or trace-driven root-cause attribution exists.

Evidence:
- backend/apps/telemetry/models.py:194-195 (`trace_id`, `span_id`)
- backend/apps/telemetry/otel.py:42-78 (`resourceSpans`)

Execution flow:
Extracts flat span duration observations and error logs.

Runtime verification:
Passed in `telemetry/tests.py` (`dev.sqlite3` has 0 `StructuredLogEvent` rows).

Limitations:
Parent-child span hierarchy and cross-service trace correlation are unused.

Missing components:
Trace-tree correlation in `Noir-Diagnose` and UI.

Dependencies:
`otel.py`, `StructuredLogEvent`.

Recommended next action:
Preserve `parent_span_id` and service name in `otel.py` for trace diagnostics.

### U13 — Metrics and logs correlation

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Supporting ML infrastructure

Description:
`StructuredLogEvent`, `TelemetryObservation`, and `ExecutionTelemetrySummary` all share `test_run` FK, `campaign` FK, and `timestamp` (`GET /telemetry/runs/<run_id>/` returns both summary & windows, and `StructuredLogsListView` lists logs), **but** no automated engine correlates log error spikes with metric anomalies.

Evidence:
- backend/apps/telemetry/models.py:12-217
- backend/apps/telemetry/views.py:87-195

Execution flow:
Shared relational keys enable manual/API joining per `test_run_id`.

Runtime verification:
Passed in `telemetry/tests.py`.

Limitations:
Frontend `TelemetryWorkspace.tsx` doesn't show `StructuredLogEvent`s alongside run metrics, and `AnomalyDetector` ignores `StructuredLogEvent`.

Missing components:
Log-rate spike feature in `AnomalyDetector` and log panel in `TelemetryWorkspace.tsx`.

Dependencies:
`apps.telemetry`.

Recommended next action:
Feed `StructuredLogEvent` error counts into `TemporalFeatureExtractor`.

### U14 — Git repository integration

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Conventional software automation

Description:
Local `git` CLI integration in `noir recommend`, `noir regression`, and `noir campaign run` records `commit`, `dirty`, and `git diff` changed files; no server-side Git hosting integration.

Evidence:
- cli/cmd/recommend.go:42-60
- cli/cmd/regression.go:330-355
- cli/cmd/campaign.go:112-125

Execution flow:
Executes local `git` commands in developer/CI workspace.

Runtime verification:
Git SHA/dirty checks tested in `regression_test.go` & `campaign_test.go`; `recommend.go` untested.

Limitations:
Requires local `.git` checkout; no GitHub/GitLab app or webhook.

Missing components:
Git webhook / GitHub App integration.

Dependencies:
`git` binary.

Recommended next action:
Add `recommend_test.go`.

### U15 — Pull request integration

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
Backend `PullRequestTestSelection` models PR selection by commit SHAs, **but** there is no GitHub/GitLab PR status check, PR comment bot, or webhook integration.

Evidence:
- backend/apps/projects/pr_selection.py
- .github/workflows/verify.yml

Execution flow:
Inspected workflows and `apps/accounts/services/github.py` (login only).

Runtime verification:
Confirmed by static inspection.

Limitations:
No automated PR workflow.

Missing components:
GitHub Action posting `noir recommend` results as PR comments/checks.

Dependencies:
GitHub API.

Recommended next action:
Create a reusable PR workflow calling `noir recommend`.

### U16 — CI/CD reliability gates

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Conventional software automation

Description:
`noir regression` and `noir campaign run` return deterministic non-zero exit codes (`1`/`2`) suitable for CI pipelines, and Noir's own `.github/workflows/verify.yml` gates PRs/releases — **but** `verify.yml` skips 7 of 8 Django apps (`accounts`, `users`, `intelligence`, `campaigns`, `telemetry`, `lab`, `ml_models`), and Noir provides no packaged GitHub Action / CI reliability gate template.

Evidence:
- .github/workflows/verify.yml:22 (`python manage.py test apps.projects` only)
- cli/cmd/regression.go:180-190
- cli/cmd/campaign.go:165-175

Execution flow:
CI workflow runs `apps.projects` tests + CLI build/test + frontend lint/build.

Runtime verification:
Inspected `.github/workflows/verify.yml` directly.

Limitations:
Critical AI/ML/Campaign/Telemetry apps are NOT tested in CI!

Missing components:
Update `.github/workflows/verify.yml` to run `manage.py test apps` (all apps) and publish CI gate templates.

Dependencies:
`.github/workflows/verify.yml`.

Recommended next action:
Add `apps.intelligence`, `apps.campaigns`, `apps.telemetry`, `apps.lab`, `apps.ml_models` to `.github/workflows/verify.yml`.

### U17 — Automated regression execution in CI

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Conventional software automation

Description:
`noir regression` and `noir campaign run` work in headless CI with `--local` or remote API + tokens, **but** no CI workflow in `.github/workflows/` uses them and `cli/cmd/regression.go` / `campaign.go` have no non-interactive API-token env var login (relying on `~/.noir/credentials.json` or keyring unless `noir login` ran).

Evidence:
- cli/cmd/regression.go
- cli/cmd/campaign.go
- cli/internal/auth/storage.go:15-150 (no `NOIR_ACCESS_TOKEN` env var fallback)
- .github/workflows/verify.yml

Execution flow:
Inspected `cli/internal/auth/storage.go`; tokens come from OS keyring or `~/.noir/credentials.json`.

Runtime verification:
CLI loop unit tests pass in `make -C cli test`.

Limitations:
No `NOIR_API_TOKEN` / service-account token auth for headless CI runners!

Missing components:
API token / service-account auth support in backend & `cli/internal/auth/storage.go`.

Dependencies:
`cli/internal/auth`, `apps.accounts`.

Recommended next action:
Add project/CI service tokens (`NOIR_TOKEN`) for headless CI execution.

### U18 — Intelligent test selection in CI

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`noir recommend` is not integrated into `.github/workflows/verify.yml`, does not execute tests, and lacks headless CI token auth (`U17`).

Evidence:
- .github/workflows/verify.yml
- cli/cmd/recommend.go

Execution flow:
Inspected `.github/workflows/` and `recommend.go`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Intelligent test selection is manual.

Missing components:
CI token auth + `noir recommend --run`.

Dependencies:
`recommend.go`, `auth/storage.go`.

Recommended next action:
Enable `noir recommend --run` in CI once service tokens exist.

### U19 — Background experiment execution

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Autonomous orchestration

Description:
`TestingCampaign` (`apps/campaigns`) + `noir campaign run` and `FaultInjection` + `noir fault listen` support asynchronous CLI worker polling against backend queues, **but** `LabCampaignRunView`, `LabBreakpointView`, and `ModelTrainView` execute synchronously inside the Django HTTP request thread.

Evidence:
- backend/apps/campaigns/coordinator.py (async runner poll/dispatch)
- cli/cmd/fault.go:457-762 (`noir fault listen`)
- backend/apps/lab/views.py:31-108 (synchronous)
- backend/apps/ml_models/views.py:116-143 (synchronous)

Execution flow:
Real campaigns & faults dispatch asynchronously to CLI worker daemons; Lab & ML training block HTTP workers.

Runtime verification:
Passed in `campaigns/tests.py` and `test_fault_execution.py`.

Limitations:
No server-side Celery/RQ worker for long Lab/ML jobs.

Missing components:
Server-side background task queue for `LabExperimentRunner` and `ModelTrainView`.

Dependencies:
Django / Daphne, CLI daemon workers.

Recommended next action:
Offload `extended` Lab matrices and model training to background workers.

### U20 — Concurrent campaign management

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Autonomous orchestration

Description:
`CampaignSafetyEngine` caps active campaigns (`MAX_ACTIVE_CAMPAIGNS_PER_PROJECT = 3`), `ExecutionBudgetManager` uses `select_for_update()`, `ControlledParallelStrategy` avoids concurrent faults on shared targets, and `CampaignOrchestrator` enforces lease fencing (`lease_token`).

Evidence:
- backend/apps/campaigns/safety.py:37,70-75
- backend/apps/campaigns/budget.py:28-115
- backend/apps/campaigns/strategies.py:97-124
- backend/apps/campaigns/coordinator.py:580-720

Execution flow:
Supports `max_concurrency` `1..8` across distinct targets with stale-runner lease fencing.

Runtime verification:
Passed in `campaigns/tests.py` (`test_controlled_parallel_prevents_concurrent_same_target_faults`, `test_lease_expiration_and_fencing_blocks_stale_runner`).

Limitations:
Production concurrency safety relies on Postgres row locking (SQLite locks whole DB).

Missing components:
None in coordination logic.

Dependencies:
`CampaignOrchestrator`, Postgres.

Recommended next action:
Test multi-worker parallel campaign dispatch against Postgres.

### U21 — Persistent job state

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`TestingCampaign`, `CampaignTestItem`, `ExecutionAttempt`, `ActiveFaultLease`, `CampaignRunner`, `FaultInjection`, and `LabExperimentRun` persist full state transitions in SQL.

Evidence:
- backend/apps/campaigns/models.py:30-338
- backend/apps/projects/models.py:145-192

Execution flow:
Survives server restarts; stale leases are reconciled by `reclaim_expired_leases`.

Runtime verification:
Passed in `campaigns/tests.py`.

Limitations:
`ModelTrainView` and `LabBreakpointView` have no persistent job state during execution (only final record).

Missing components:
Persistent `TrainingJob` state.

Dependencies:
Django DB.

Recommended next action:
Add `TrainingJob` state model if training moves async.

### U22 — Recovery from interrupted executions

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Autonomous orchestration

Description:
`CampaignOrchestrator.reclaim_expired_leases()` detects stale runners (`> 90s` heartbeat timeout) and expired attempt leases, marks `ExecutionAttempt` `LEASE_EXPIRED`, marks `ActiveFaultLease` `CLEANUP_REQUESTED`/`EXPIRED`, blocks redispatch until `verify_fault_cleanup`, and allows `resume_campaign`; CLI signal handlers cancel cleanly on `SIGINT`/`SIGTERM`.

Evidence:
- backend/apps/campaigns/coordinator.py:88-179,1050-1118
- cli/cmd/campaign.go:130-145
- cli/cmd/regression.go:145-160

Execution flow:
Reconciles interrupted workers via `POST /campaigns/reconcile/` and automatically on `GET /campaigns/` & `/dispatch/`.

Runtime verification:
Passed in `campaigns/tests.py` and `regression_test.go`.

Limitations:
`noir fault listen` marks running faults `FAILED` only if cleanup runs; abrupt `SIGKILL` of `noir fault` leaves container fault active until manual clear or container restart.

Missing components:
Periodic server-side stale `FaultInjection` watchdog mirroring `reclaim_expired_leases`.

Dependencies:
`CampaignOrchestrator`, `ActiveFaultLease`.

Recommended next action:
Add stale-fault lease cleanup to `FaultInjection` too.

### U23 — Multi-project isolation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Strict `project` foreign keys and `get_project_with_permission()` isolate projects across `projects`, `intelligence`, `campaigns`, `telemetry`, `lab`, `ml_models`, and WebSocket `ProjectLogsConsumer`.

Evidence:
- backend/apps/projects/views.py:17-47
- backend/apps/projects/consumers.py:25-60
- backend/apps/ml_models/tests.py:367-370

Execution flow:
Every query filters by `project=self.project`; WebSockets reject unauthorized users with code `4003`.

Runtime verification:
Passed across all backend test suites (`403` verified in every app).

Limitations:
Company users share access to projects owned by users in their `CompanyProfile`; note `get_project_with_permission` ignores `project.visibility == 'public'`.

Missing components:
None critical.

Dependencies:
`get_project_with_permission`.

Recommended next action:
Keep strict tenant isolation.

### U24 — Real-world benchmarking

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
All ML, simulation, adaptive savings, and breakpoint numbers come from Noir Lab's synthetic `shop_service.py` (or tiny 10-probe ingest timing in `telemetry/tests.py`). No benchmark evaluates Noir's ML/Explore/Campaign features across real open-source applications.

Evidence:
- backend/apps/ml_models/tests.py (uses `LabExperimentRunner` synthetic data)
- backend/apps/telemetry/tests.py (`[Telemetry Overhead Benchmark] 10-probe batch ingest duration: 127.61 ms`)
- dev.sqlite3 (all datasets are `dormcare-lab-ds*` synthetic Lab runs)

Execution flow:
Inspected all tests and `dev.sqlite3`.

Runtime verification:
Confirmed by static inspection and `dev.sqlite3` query.

Limitations:
Real-world predictive accuracy, adaptive savings without missed regressions, and anomaly FPR on production microservices are unmeasured.

Missing components:
Real-application benchmark suite across external microservices.

Dependencies:
Dockerized real target services.

Recommended next action:
Benchmark `Noir-Predict`, `Noir-Detect`, and `Noir-Explore` against 2–3 real open-source microservices.

### U25 — Validation against multiple application architectures

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Conventional software automation

Description:
`Lynx` and `test_detector` recognize multiple stacks (Python, Node, Go, Rust, Java, PHP, Ruby) in Go unit tests, and `noir-lab` has 6 variants of a Python shop service — **but** intelligence/ML/Lab runtime validation has only ever executed against the single-process Python `shop_service` and Django unit-test mocks.

Evidence:
- cli/internal/lynx/profiler_test.go (Python/Django, Node/React)
- cli/internal/detector/test_detector_test.go (Go, Node)
- noir-lab/applications/shop_service.py (single Python architecture)

Execution flow:
Stack detection is multi-language; ML/Lab validation is single-architecture Python.

Runtime verification:
Passed in `make -C cli test` and `manage.py test apps`.

Limitations:
Regression code generation (`render`) is pytest-only; Lab fixtures are Python-only.

Missing components:
Multi-architecture Lab fixtures (Node/Go/Java + DB) and non-Python regression generators.

Dependencies:
`cli/internal/lynx`, `regression_execution.py`.

Recommended next action:
Validate Noir intelligence against Go/Node/Java Dockerized targets.

### Category V — Safety, security and governance

### V01 — Authentication enforcement

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
DRF enforces `JWTAuthentication` + `IsAuthenticated` globally (`settings.py:111-117`), WebSockets authenticate JWT tokens (`consumers.py`), and CLI uses OS keyring/0600 credentials — **however**, `RegisterView.post` (`accounts/views.py:70-97`) has an unauthenticated account-takeover bug where registering an existing OAuth user's email without a `PASSWORD` `SocialAuth` sets a password on their account without email verification!

Evidence:
- backend/backend/settings.py:111-146
- backend/apps/projects/consumers.py:25-60
- backend/apps/accounts/views.py:70-97 (`RegisterView.post` password overwrite risk)

Execution flow:
All API endpoints (except login/register/health/installers) require valid JWTs.

Runtime verification:
JWT 401 checks passed in `manage.py test apps`; `RegisterView` bug found via static inspection.

Limitations:
`RegisterView.post` allows setting a password on an existing OAuth-only account by email without verification.

Missing components:
Reject `RegisterView.post` with `400` whenever `User` with that email already exists.

Dependencies:
`SimpleJWT`, `accounts/views.py`.

Recommended next action:
Fix `RegisterView.post` (`accounts/views.py:70-97`) immediately to block duplicate-email password overwrite.

### V02 — Project-level authorization

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`get_project_with_permission()` (`projects/views.py:17-47`) enforces project ownership, company association, team assignment, or admin privileges across all `projects`, `intelligence`, `campaigns`, `telemetry`, `lab`, and `ml_models` views and WebSockets.

Evidence:
- backend/apps/projects/views.py:17-47
- backend/apps/projects/consumers.py:45-58

Execution flow:
Every `ProjectScopedView` / `ProjectIntelligenceView` resolves project via `get_project_with_permission`.

Runtime verification:
Passed `403` tests in every backend app (`manage.py test apps`).

Limitations:
`LoopReview` (`projects/loop_review.py:32`) additionally enforces `run__executor=request.user`, blocking project teammates from reviewing each other's runs.

Missing components:
Relax `LoopReview` `run__executor` to allow any authorized project member.

Dependencies:
`get_project_with_permission`.

Recommended next action:
Preserve strict project RBAC across all endpoints.

### V03 — Role-based access control

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Conventional software automation

Description:
Enforces `IsAdmin` on `/api/user/` and `/api/accounts/admin/companies/`, and role separation in frontend `<ProtectedRoute>` — **but** `CompanyProfileSerializer` (`accounts/serializers.py:6-21`) leaves `status` writable, allowing a pending/rejected company user to self-approve via `PATCH /api/accounts/company/me/` or `/api/accounts/profile/` (`views.py:230-243,543-549`)! Also `User.Role` lacks an `admin` choice despite `IsAdmin` checking `role == 'admin'`.

Evidence:
- backend/apps/users/permissions.py:4-13 (`IsAdmin`)
- backend/apps/accounts/serializers.py:6-21 (`CompanyProfileSerializer` missing `status` in `read_only_fields`)
- backend/apps/accounts/views.py:230-243,543-549

Execution flow:
Admin views check `IsAdmin`; company profile endpoints expose writable `status`.

Runtime verification:
Admin `403` checks passed in `users/tests.py`; self-approval bug confirmed by static inspection.

Limitations:
Critical RBAC privilege escalation: pending/rejected companies can set `status='approved'` via PATCH.

Missing components:
Add `'status'` to `CompanyProfileSerializer.Meta.read_only_fields` immediately.

Dependencies:
`apps.accounts`, `apps.users`.

Recommended next action:
Make `CompanyProfileSerializer.status` read-only immediately.

### V04 — AI credential protection

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L5
Intelligence type: Conventional software automation

Description:
Zero external AI API keys are required, stored, or read by Noir; `redact_sensitive()` also strips `api_key`, `token`, `secret`, `password`, and `Authorization` headers from drafts, logs, and recommendations.

Evidence:
- backend/apps/intelligence/redaction.py:1-21
- backend/requirements.txt

Execution flow:
No AI credentials exist in the architecture.

Runtime verification:
Passed in `intelligence/tests.py` and `telemetry/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`redact_sensitive`.

Recommended next action:
Keep zero external AI credentials.

### V05 — Sensitive log redaction

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`redact_sensitive()` (`intelligence/redaction.py:1-21`) scrubs keys, URLs, Bearer/Basic auth, secrets, emails, and IPv4s in `regression_drafts`, `regression_execution`, `case_history`, `experiment_recommendations`, and `StructuredLogEvent`/`otel.py` — **but** `TestRunListCreateView` (`noir test`/`noir run` logs) and `ProjectFaultAppendLogAPIView`/`Batch` (`FaultInjectionLog`) do NOT run `redact_sensitive()`.

Evidence:
- backend/apps/intelligence/redaction.py:1-21
- backend/apps/telemetry/otel.py:15-40
- backend/apps/projects/views.py (no `redact_sensitive` on `TestRun` or `FaultInjectionLog`)

Execution flow:
Applied selectively in intelligence & OTel modules.

Runtime verification:
Passed in `intelligence/tests.py`, `test_case_history.py`, `telemetry/tests.py`.

Limitations:
Raw logs from `noir test`, `noir run`, and `noir fault` could persist unredacted tokens/URLs/emails in `TestRun.logs` or `FaultInjectionLog.message`.

Missing components:
Apply `redact_sensitive()` on `TestRun.logs` and `FaultInjectionLog` ingestion.

Dependencies:
`redact_sensitive`.

Recommended next action:
Apply `redact_sensitive()` uniformly to `TestRun` and `FaultInjectionLog`.

### V06 — Prompt injection protection

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
No external/local LLM executes prompts (`0` prompt interpolation sites), `DraftContent` validates schema/references, `Mapping` uses regex identifier + type allowlists + `repr()`, and `parse_report` blocks XML `<!DOCTYPE`/`<!ENTITY`.

Evidence:
- backend/apps/intelligence/templates.py
- backend/apps/projects/regression_execution.py:16-42
- backend/apps/projects/case_history.py:29-70

Execution flow:
Untrusted text in requirements, fault logs, or JUnit XML cannot hijack an LLM prompt or inject executable Python.

Runtime verification:
Passed in `test_requirements.py`, `test_regression_execution.py`, `test_case_history.py`.

Limitations:
If a local/external LLM is introduced later, prompt isolation & output validation will need expansion.

Missing components:
None currently.

Dependencies:
Deterministic templates.

Recommended next action:
Keep strict schema validation if LLMs are ever added.

### V07 — Structured AI output validation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`DraftContent` (`regression_drafts.py:18-36`) and `validate_prediction_response` (`intelligence/contracts.py:115-165`) strictly validate output schemas, probability bounds `[0, 1]`, finite floats, and explicit `unavailable` semantics.

Evidence:
- backend/apps/projects/regression_drafts.py:18-36
- backend/apps/intelligence/contracts.py:115-165

Execution flow:
Rejects or intercepts malformed/fabricated provider responses before policy decisions.

Runtime verification:
Passed in `intelligence/tests.py` (`test_invalid_ml_response_is_intercepted_safely`).

Limitations:
None.

Missing components:
None.

Dependencies:
`DraftContent`, `validate_prediction_response`.

Recommended next action:
Maintain strict validation invariants.

### V08 — Generated code sandboxing

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Conventional software automation

Description:
Generated pytest code is safely constrained to `assert type(actual) is type(expected) and actual == expected` using `repr()`-escaped values and SHA-256 verification, **but** execution runs directly via host `pytest` without container/OS sandboxing (`A21`).

Evidence:
- backend/apps/projects/regression_execution.py:16-42
- cli/cmd/regression.go:199-235
- cli/cmd/campaign.go:220-245

Execution flow:
Generation is safe against injection; runtime `pytest` runs with full runner host privileges.

Runtime verification:
Digest enforcement verified in `regression_test.go` and `campaign_test.go`.

Limitations:
No container/cgroup/seccomp sandbox around `pytest` execution.

Missing components:
Containerized pytest runner.

Dependencies:
Docker.

Recommended next action:
Isolate `noir regression` and `noir campaign run` execution inside Docker containers.

### V09 — Protection against arbitrary command execution

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`noir regression` enforces `resolvePytestCommand` (`pytest`/`py.test`/`-m pytest`) and regex `^def (test_\w+)\(` + SHA-256 digest matching, `Mapping` blocks non-identifier fixtures/keywords, and `cli/internal/faults` uses an allowlisted executor registry (`docker exec` args array without shell interpolation for restart/stop) — **but** `noir test -c <cmd>` and `noir run -c <cmd>` run `sh -c <cmd>` locally, and `docker/manager.go` uses `sh -c` inside containers.

Evidence:
- cli/cmd/regression.go:199-235,310-330
- cli/cmd/test.go:42 (`sh -c`)
- cli/cmd/run.go:180 (`sh -c`)
- backend/apps/projects/regression_execution.py:16-42

Execution flow:
Backend never executes shell commands or generated test files directly; CLI gates regression scripts by SHA-256.

Runtime verification:
Passed in `regression_test.go`, `campaign_test.go`, `test_regression_execution.py`.

Limitations:
`noir test`/`noir run` accept arbitrary user shell commands locally (intended CLI runner behavior).

Missing components:
None for local CLI; keep backend completely free of arbitrary command execution.

Dependencies:
SHA-256 verification, `Mapping`.

Recommended next action:
Ensure backend never executes `ApprovedRegressionTest.source`.

### V10 — Human approval before executing generated tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Tests cannot be executed via `noir regression` or `TestingCampaign` without an `ApprovedRegressionTest` created via explicit human `intent='approve'` with matching SHA-256 `digest`.

Evidence:
- backend/apps/projects/regression_execution.py:99-124
- backend/apps/campaigns/serializers.py:58-82
- cli/cmd/regression.go:199-206

Execution flow:
Verified both on backend campaign creation and CLI file execution.

Runtime verification:
Passed in `test_regression_execution.py`, `campaigns/tests.py`, `regression_test.go`, `campaign_test.go`.

Limitations:
None.

Missing components:
None.

Dependencies:
`ApprovedRegressionTest`, SHA-256 digest.

Recommended next action:
Maintain mandatory digest-locked human approval.

### V11 — Human approval before dangerous experiments

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`CampaignSafetyEngine` blocks `'prod'` unless `production_authorized=True` AND `safety_policy.allow_production=True`, `noir fault inject` prompts `[y/N]` unless `-y`, and `ExperimentRecommendationsView` never auto-queues faults — **but** any authenticated project developer can pass `production_authorized: true` in `POST /campaigns/` without a separate admin/owner approval check, and manual `POST /faults/` has no production confirmation check.

Evidence:
- backend/apps/campaigns/safety.py:47-63
- cli/cmd/fault.go:220-245 (`[y/N]` prompt)
- backend/apps/projects/experiment_recommendations.py:147

Execution flow:
Requires explicit flags/confirmations; doesn't require second-person approval for `production_authorized`.

Runtime verification:
Passed in `campaigns/tests.py`.

Limitations:
Single developer can self-authorize `production_authorized` on a campaign.

Missing components:
Require company/admin/owner role or two-person approval for `production_authorized`.

Dependencies:
`CampaignSafetyEngine`.

Recommended next action:
Restrict `production_authorized` to project owners/admins.

### V12 — Fault intensity limits

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
`CampaignSafetyEngine` (`safety.py:118-175`), `projects/serializers.py` (`FaultInjectionCreateSerializer`), `LabBreakpointView` (`limit_ms` `1..500`, `workers` `0..4`, `max_delay_ms` `10..400`), and `cli/cmd/fault.go` enforce strict parameter bounds (e.g., `latency_ms` `1..10000`, `loss_percent` `0.1..100`, `memory_mb` `16..4096`).

Evidence:
- backend/apps/campaigns/safety.py:118-175
- backend/apps/projects/serializers.py:375-425
- backend/apps/lab/views.py:36-41

Execution flow:
Rejects out-of-range fault intensities with HTTP `400`.

Runtime verification:
Passed in `campaigns/tests.py`, `lab/tests.py`, `test_fault_execution.py`.

Limitations:
Manual `FaultInjection` allows up to `memory_mb=4096`, `latency_ms=10000`, whereas `CampaignSafetyEngine` uses configurable `max_intensity` (default `5000`/`100`/`8`/`2048`).

Missing components:
Unify bounds across manual `FaultInjection` and `CampaignSafetyEngine`.

Dependencies:
`CampaignSafetyEngine`, serializers.

Recommended next action:
Align `FaultInjectionCreateSerializer` limits with `CampaignSafetyEngine`.

### V13 — Fault duration limits

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Manual `FaultInjection` enforces `duration` (`1..300s`), `CampaignSafetyEngine` enforces `duration` (`1..120s`) and `execution_timeout_seconds` (`5..900s`), and `cli/cmd/fault.go` clamps durations.

Evidence:
- backend/apps/projects/serializers.py:365-372
- backend/apps/campaigns/safety.py:90,125

Execution flow:
Rejects excessive fault durations at API boundary.

Runtime verification:
Passed in `campaigns/tests.py` and `test_fault_execution.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
Serializers, `CampaignSafetyEngine`.

Recommended next action:
Keep strict upper bounds on fault duration.

### V14 — Campaign execution limits

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Bounds `max_total_attempts <= 100`, `max_attempts_per_test <= 20`, `max_duration_seconds <= 7200`, `max_concurrency <= 8`, `max_infra_retries <= 10`, and max `3` active campaigns per project.

Evidence:
- backend/apps/campaigns/serializers.py:41-47
- backend/apps/campaigns/safety.py:37,70-95

Execution flow:
Validated at campaign creation and enforced atomically by `ExecutionBudgetManager`.

Runtime verification:
Passed in `campaigns/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`ExecutionBudgetManager`, `CampaignSafetyEngine`.

Recommended next action:
Keep strict upper caps.

### V15 — Emergency cancellation

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`POST /campaigns/<id>/emergency-stop/` (`emergency_stop_campaign`), `POST /campaigns/<id>/cancel/`, `POST /faults/<id>/cancel/`, and CLI `SIGINT`/`SIGTERM` handlers provide immediate cancellation.

Evidence:
- backend/apps/campaigns/coordinator.py:320-397
- backend/apps/projects/views.py:660-715
- cli/cmd/campaign.go:130-145

Execution flow:
Blocks further dispatches immediately, triggers fault cleanup, and transitions to `SAFETY_ABORTED`/`CANCELLED`.

Runtime verification:
Passed in `campaigns/tests.py`, `test_fault_execution.py`, `regression_test.go`.

Limitations:
None.

Missing components:
None.

Dependencies:
`CampaignOrchestrator`, `ProjectFaultCancelAPIView`.

Recommended next action:
Keep emergency stop prominent in `CampaignWorkspace.tsx`.

### V16 — Automatic fault cleanup

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
`cli/internal/faults/executors/*.go` implement `Rollback()` on `defer`, `breakpoint_campaign.py` & `runner.py` clear faults in `finally`, and `ActiveFaultLease` + `verify_fault_cleanup` block campaign resumption/completion until cleanup is verified.

Evidence:
- cli/internal/faults/executors/network.go
- cli/internal/faults/executors/stress.go
- backend/apps/campaigns/coordinator.py:1050-1118
- noir-lab/breakpoint_campaign.py:53-55

Execution flow:
Guarantees cleanup on completion, failure, timeout, and cancellation.

Runtime verification:
Passed in `campaigns/tests.py` and `lab/tests.py`.

Limitations:
If a CLI `noir fault` process receives `SIGKILL` (`-9`), host `defer` cannot run (unlike `ActiveFaultLease` reconciliation on campaigns).

Missing components:
Timeout-based container fault cleanup watchdog on daemon restart.

Dependencies:
`ActiveFaultLease`, Docker CLI.

Recommended next action:
Add startup stale-fault cleanup (`tc qdisc del` / `pkill`) in `noir fault listen`.

### V17 — Automatic recovery checks

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Runs post-clear recovery probes in `breakpoint_campaign.py` (`recovery_failed` stop), `LabExperimentRunner`, and `cli/internal/faults/experiment.go` (measuring RTO and sustained healthy streaks); `CampaignOrchestrator` verifies cleanup before next dispatch.

Evidence:
- noir-lab/breakpoint_campaign.py:56-57
- cli/internal/faults/experiment.go:250-340
- backend/apps/campaigns/coordinator.py:1050-1118

Execution flow:
Verifies service returns to baseline health after fault removal.

Runtime verification:
Passed in `lab/tests.py`, `campaigns/tests.py`, `test_measurement_invariants.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`experiment.go`, `breakpoint_campaign.py`.

Recommended next action:
Keep mandatory post-fault recovery checks.

### V18 — Model deployment approval gates

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`registry.py` enforces `VALIDATED -> APPROVED -> SHADOW_DEPLOYED -> ACTIVE` with SHA-256 artifact integrity verification and blocks `VALIDATION_FAILED`/`QUARANTINED` models.

Evidence:
- backend/apps/ml_models/registry.py:13-77

Execution flow:
Cannot deploy (`ACTIVE`) an unvalidated, unapproved, or tampered model.

Runtime verification:
Passed in `ml_models/tests.py`.

Limitations:
`compare_champion_vs_challenger` is not enforced as a gate prior to `ACTIVE` (`Q24`); any project member can approve (`P11`).

Missing components:
Enforce comparison gate and optional role restriction for approval.

Dependencies:
`registry.py`.

Recommended next action:
Require comparison pass or explicit override before replacing an active champion.

### V19 — Audit logs

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Persists immutable `ModelPromotionEvent`, `CampaignEvent`, `ExecutionDecision`, `AdaptiveDecisionRecord`, `ShadowPredictionRecord`, and `FaultInjectionLog` audit trails.

Evidence:
- backend/apps/ml_models/models.py:83-97,100-148,210-250
- backend/apps/campaigns/models.py:245-285
- backend/apps/intelligence/models.py:9-94

Execution flow:
Every model transition, campaign lifecycle step, and AI/policy decision records actor, timestamp, and reason.

Runtime verification:
Passed across all backend test suites.

Limitations:
Standard user/company admin actions (e.g., `UserDetailView.delete`, `CompanyProfile` approval) have no dedicated security audit log table beyond Django stdout request logs.

Missing components:
Security audit log model for auth/RBAC/admin mutations.

Dependencies:
Django ORM.

Recommended next action:
Add security audit logging for user/company/policy administrative changes.

### V20 — AI decision traceability

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
`ExecutionDecision` links `project`, `run`, `regression_execution`, `policy_rule_id`, `observation_contract`, `prediction_contract`, and `explanation`; `AdaptiveDecisionRecord` links `campaign`, `attempt`, `policy`, `model_version`, `p_immediate_failure`, and `explanation`.

Evidence:
- backend/apps/intelligence/models.py:9-94
- backend/apps/ml_models/models.py:210-250

Execution flow:
Every automated repeat/stop decision is traceable to exact inputs, policy rule, and model version.

Runtime verification:
Passed in `intelligence/tests.py` and `ml_models/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`ExecutionDecision`, `AdaptiveDecisionRecord`.

Recommended next action:
Keep decision traceability invariant.

### V21 — Model artifact security

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Artifacts use safe JSON serialization (zero `pickle`/`joblib` code execution risk) protected by SHA-256 `artifact_sha256` verified on promotion and `NoirPredictPredictor` inference — **but** `AnomalyDetector.assess` (`detect_pipeline.py:322-375`) does not call `verify_artifact_integrity` before scoring `IsolationForest` JSON.

Evidence:
- backend/apps/ml_models/artifacts.py:11-85
- backend/apps/ml_models/predict_pipeline.py:447-456
- backend/apps/ml_models/detect_pipeline.py:322-375 (missing integrity check)

Execution flow:
`Noir-Predict` rejects tampered artifacts at inference; `Noir-Detect` only checks at promotion.

Runtime verification:
Tampering rejection tested for `Noir-Predict` in `ml_models/tests.py`.

Limitations:
Missing runtime `verify_artifact_integrity` check in `AnomalyDetector.assess`.

Missing components:
Add `verify_artifact_integrity` call inside `AnomalyDetector.assess`.

Dependencies:
`artifacts.py`, `detect_pipeline.py`.

Recommended next action:
Add runtime SHA-256 verification to `AnomalyDetector.assess`.

### V22 — Dataset privacy protection

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Enforces project isolation (`LabDatasetVersion` & `TelemetryDatasetExport` scoped per `project`) and strips sensitive keys/patterns in `StructuredLogEvent` via `ALLOWED_ATTRIBUTE_KEYS` + `redact_sensitive()` — **but** `LabDatasetExportView` and `TelemetryDatasetExportView` do not scrub raw `TestRun.logs` if exported elsewhere, and `backend/seed_production_demo.py` contains hardcoded personal usernames (`AmalSKumar0`, `athulya-r-mohan`) while `AdminManageUsers.tsx` contains personal email/username in `fallbackUsers`.

Evidence:
- backend/apps/telemetry/contracts.py:79-100
- backend/apps/lab/views.py:165-190
- backend/seed_production_demo.py:6,39-91
- frontend/src/pages/AdminManageUsers.tsx:10-53

Execution flow:
Dataset records contain numeric/categorical telemetry features without PII fields.

Runtime verification:
Passed in `lab/tests.py` and `telemetry/tests.py`.

Limitations:
Hardcoded personal usernames/emails in `seed_production_demo.py` and `AdminManageUsers.tsx`.

Missing components:
Remove hardcoded personal identifiers from `AdminManageUsers.tsx` and `seed_production_demo.py`.

Dependencies:
`telemetry/contracts.py`, `AdminManageUsers.tsx`.

Recommended next action:
Scrub personal data from frontend fallback arrays and seeder scripts.

### V23 — Cross-project data leakage prevention

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
All models, datasets, telemetry, campaigns, drafts, and anomaly baselines are strictly filtered by `project` FK and guarded by `get_project_with_permission()`; `NoirPredictTrainer` and `NoirPredictPredictor` explicitly validate `dataset.project_id == project.pk` and `model.project_id == project.pk`.

Evidence:
- backend/apps/ml_models/predict_pipeline.py:198,415
- backend/apps/projects/views.py:17-47

Execution flow:
Zero cross-project pooling or inference exists.

Runtime verification:
Passed in `ml_models/tests.py`, `lab/tests.py`, `telemetry/tests.py`, `campaigns/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`ProjectScopedView`, `get_project_with_permission`.

Recommended next action:
Maintain strict project isolation.

### V24 — External provider timeout handling

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
No external AI providers exist; external OAuth HTTP calls (`github.py`, `google.py`) use `timeout=10`, Go CLI `api.Client` uses `30s`–`120s` HTTP timeouts, `ChaosProbe` uses `3s` timeout, and `LabExperimentRunner` uses `2.0s` timeout.

Evidence:
- backend/apps/accounts/services/github.py:30,50 (`timeout=10`)
- backend/apps/accounts/services/google.py (`timeout=10`)
- cli/internal/api/client.go:33 (`30 * time.Second`), `SetTimeout`
- backend/apps/lab/runner.py:61,72 (`timeout=2.0`)

Execution flow:
All HTTP calls specify explicit timeouts.

Runtime verification:
Verified via static inspection and `TestLabRunTimeoutFlagAndClientSetTimeout` (`make -C cli test`).

Limitations:
None in timeout specification.

Missing components:
None.

Dependencies:
`requests`, Go `net/http`.

Recommended next action:
Keep explicit timeouts on all HTTP clients.

### V25 — Rate limiting

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
DRF global throttles enforce `anon: 300/min` and `user: 1200/min` (`settings.py:118-129`), with tighter scopes on `login`/`register` (`10/min`) and `user_delete` (`20/min`) — **but** heavy synchronous compute endpoints (`POST /ml/models/train/`, `POST /lab/campaigns/`, `POST /lab/breakpoint/`) have no stricter per-endpoint rate limit than `1200/min`!

Evidence:
- backend/backend/settings.py:118-129
- backend/apps/accounts/throttles.py
- backend/apps/users/throttles.py

Execution flow:
Global `UserRateThrottle` applies `1200/min` (`20 req/sec`) uniformly to ML training and Lab endpoints.

Runtime verification:
Static-verified in `settings.py`; frontend `429` throttle countdown verified statically in `api.ts:157-190`.

Limitations:
`1200/min` on synchronous `ModelTrainView` / `LabCampaignRunView` allows easy CPU/worker exhaustion DoS by an authenticated user.

Missing components:
Dedicated strict `ScopedRateThrottle` (e.g. `10/min`) on `/ml/models/train/`, `/lab/campaigns/`, `/lab/breakpoint/`.

Dependencies:
DRF Throttling.

Recommended next action:
Add strict rate limits to synchronous ML training and Lab campaign endpoints.

### V26 — Inference failure handling

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
`DeterministicExecutionController` catches provider exceptions and invalid responses (`controller.py:124-160`), `CampaignOrchestrator` wraps ML/anomaly evaluation in non-fatal `try/except` (`coordinator.py:923-924`), and `NoirPredictPredictor` returns structured unavailable status codes instead of crashing.

Evidence:
- backend/apps/intelligence/controller.py:124-160
- backend/apps/campaigns/coordinator.py:923-924
- backend/apps/ml_models/predict_pipeline.py:415-467

Execution flow:
Inference failures never abort test recording or campaign execution.

Runtime verification:
Passed in `intelligence/tests.py` and `campaigns/tests.py` (`Controller fallback`).

Limitations:
None.

Missing components:
None.

Dependencies:
`DeterministicExecutionController`, `CampaignOrchestrator`.

Recommended next action:
Keep non-fatal ML inference isolation.

### V27 — Safe deterministic fallback

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
Every ML/AI subsystem falls back to deterministic local rules (`NoirPolicyEngine`, `CONTINUE` fixed budget, `DeterministicUnavailableProvider`, deterministic templates) when ML models are absent, failed, drifted, or errored.

Evidence:
- backend/apps/intelligence/policies.py:16-166
- backend/apps/ml_models/adaptive_engine.py:43-174

Execution flow:
Safety precedence is invariant regardless of ML availability.

Runtime verification:
Passed across `intelligence/tests.py`, `ml_models/tests.py`, and `campaigns/tests.py`.

Limitations:
None.

Missing components:
None.

Dependencies:
`NoirPolicyEngine`, `AdaptiveDecisionArbiter`.

Recommended next action:
Keep deterministic fallback non-bypassable.

### V28 — Protection against unsafe autonomous actions

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
`ExperimentRecommendationsView` never auto-queues faults, `TestDraftView` never auto-approves/runs generated tests, `NoirPolicyEngine` blocks unapproved tests & `FUTURE_ROADMAP` decisions, `CampaignSafetyEngine` guards production & blast radius, and `registry.py` requires explicit promotion & integrity checks.

Evidence:
- backend/apps/projects/experiment_recommendations.py:147
- backend/apps/intelligence/policies.py:37-40,51-66
- backend/apps/campaigns/safety.py:25-219
- backend/apps/ml_models/registry.py:37-77

Execution flow:
All dangerous mutations require explicit human authorization and pass deterministic safety validation.

Runtime verification:
Passed across all backend test suites.

Limitations:
None in autonomous action guards (aside from single-user `production_authorized` in `V11`).

Missing components:
Two-person/owner authorization for `production_authorized`.

Dependencies:
`CampaignSafetyEngine`, `NoirPolicyEngine`.

Recommended next action:
Preserve human-in-the-loop gates as autonomy expands.

### Category W — Benchmarking and validation

### W01 — Automated regression generation tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Covered by `test_regression_drafts.py` (4 tests) and `test_requirements.py` (2 tests), testing template generation, `DraftContent` validation, `409` optimistic locking, `structured_input_required`, RBAC, and zero external LLM calls.

Evidence:
- backend/apps/projects/test_regression_drafts.py
- backend/apps/projects/test_requirements.py

Execution flow:
Executed under Django test runner.

Runtime verification:
Passed (`6/6` tests OK inside `manage.py test apps`).

Limitations:
Missing unit test for draft rejection/regeneration (feature itself absent).

Missing components:
None for existing capabilities.

Dependencies:
Django `APITestCase`.

Recommended next action:
Include all apps in CI `verify.yml`.

### W02 — AI analysis tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Covered by `test_report_engine.py` (11), `test_measurement_engine.py` (23), `test_measurement_invariants.py` (12), `test_case_history.py` (2), `test_ai_recommendations.py` (2), and `intelligence/tests.py` (11).

Evidence:
- backend/apps/projects/test_report_engine.py
- backend/apps/projects/test_measurement_engine.py
- backend/apps/projects/test_measurement_invariants.py
- backend/apps/projects/test_case_history.py
- backend/apps/projects/test_ai_recommendations.py
- backend/apps/intelligence/tests.py

Execution flow:
Validates statistical invariants, null preservation, root-cause rules, flaky detection, PR selection, and `DecisionExplanation`.

Runtime verification:
Passed inside `manage.py test apps` (`164/164` OK).

Limitations:
Note: `test/test_experiment_engine.py` referenced in `README.md:378` is missing from disk (only `.pyc` remains in `test/__pycache__/`), and `verify.yml` skips `apps.intelligence`.

Missing components:
Restore or remove stale reference to `test/test_experiment_engine.py` in `README.md`; run `apps.intelligence` in CI.

Dependencies:
Django `APITestCase`.

Recommended next action:
Run `apps.intelligence` in `.github/workflows/verify.yml`.

### W03 — Adaptive loop tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Covered by `intelligence/tests.py` (11), `test_regression_execution.py` (4), `cli/cmd/regression_test.go` (7), and `ml_models/tests.py` (`test_phase13_adaptive_simulation_and_arbitration`).

Evidence:
- backend/apps/intelligence/tests.py
- backend/apps/projects/test_regression_execution.py
- cli/cmd/regression_test.go
- backend/apps/ml_models/tests.py:265-292

Execution flow:
Tests budget limits, assertion stops, runner-error stops, invalid ML response interception, cancellation, and adaptive policy simulation/arbitration.

Runtime verification:
Passed in both `manage.py test apps` and `make -C cli test`.

Limitations:
`apps.intelligence` and `apps.ml_models` are omitted from `.github/workflows/verify.yml`.

Missing components:
Add `apps.intelligence` and `apps.ml_models` to `.github/workflows/verify.yml`.

Dependencies:
Django test runner, `go test`.

Recommended next action:
Include all intelligence/ML tests in CI.

### W04 — Noir-Predict tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Covered by `backend/apps/ml_models/tests.py` (`test_phase11_noir_predict_training_calibration_promotion_and_drift`, `test_artifact_integrity_rejects_tampering`, `test_validation_failed_model_cannot_promote`).

Evidence:
- backend/apps/ml_models/tests.py:140-265

Execution flow:
Tests real Lab dataset training (`80` rows), Platt calibration, unseen-variant eval, baseline comparison, SHA-256 tamper rejection, and validation failure.

Runtime verification:
Passed in `manage.py test apps` (`brier_score=0.000388`, `unseen_brier=0.004051`).

Limitations:
Omitted from `.github/workflows/verify.yml`; tests synthetic Lab data only.

Missing components:
Real-world dataset test and CI inclusion.

Dependencies:
`ml_models/tests.py`.

Recommended next action:
Run `apps.ml_models` in CI.

### W05 — Noir-Detect tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
Covered by `backend/apps/ml_models/tests.py` (`test_isolation_forest_json_serialization_matches_sklearn`, `test_phase14_noir_detect_training_and_anomaly_lifecycle`, `test_noir_detect_isolates_error_rate_when_normal_has_zero_variance`).

Evidence:
- backend/apps/ml_models/tests.py:94-106,302-462

Execution flow:
Tests sklearn-to-JSON equivalence, baseline creation, anomaly detection, suppression during expected faults, and action lifecycle.

Runtime verification:
Passed in `manage.py test apps` (`detection_recall=1.0`, `fpr=0.0476`).

Limitations:
Omitted from `.github/workflows/verify.yml`; does not test independent `test` split evaluation (`E12`).

Missing components:
Test independent `test` split and precision/FNR once implemented.

Dependencies:
`ml_models/tests.py`.

Recommended next action:
Run `apps.ml_models` in CI.

### W06 — Noir-Diagnose tests

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No `Noir-Diagnose` model or ML diagnosis test suite exists (only deterministic `RootCauseIndicator` checks in `test_report_engine.py`).

Evidence:
- backend/apps/ml_models/tests.py (no diagnose tests)
- backend/apps/projects/test_report_engine.py (deterministic rule checks only)

Execution flow:
Inspected all test files.

Runtime verification:
Confirmed by static inspection.

Limitations:
No diagnostic classification tests.

Missing components:
`Noir-Diagnose` unit and evaluation tests once implemented.

Dependencies:
`Noir-Diagnose`.

Recommended next action:
Add `Noir-Diagnose` evaluation tests alongside model implementation.

### W07 — Noir-Plan tests

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Conventional software automation

Description:
Rule-based recommendation tests exist (`test_ai_recommendations.py`: 2 tests), **but** no `Noir-Plan` ML model or planning benchmark tests exist.

Evidence:
- backend/apps/projects/test_ai_recommendations.py (2 tests)

Execution flow:
Tests coverage-gap recommendations and non-auto-queuing.

Runtime verification:
Passed in `manage.py test apps`.

Limitations:
No ML planner or cost/utility planning tests.

Missing components:
`Noir-Plan` evaluation tests.

Dependencies:
`test_ai_recommendations.py`.

Recommended next action:
Expand planning tests when `Noir-Plan` is built.

### W08 — Breakpoint search tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Covered by `backend/apps/lab/tests.py:46-68` (`test_breakpoint_campaign_boundary_and_evidence`, `test_breakpoint_campaign_validates_and_stops`), verifying `(130, 140)` boundary, combination attribution, recovery, `TestRun` storage, validation `400`, and early stops.

Evidence:
- backend/apps/lab/tests.py:46-68

Execution flow:
Tests `POST /api/project/1/lab/breakpoint/` end-to-end.

Runtime verification:
Passed in `manage.py test apps`.

Limitations:
Does not test `outcome == 'inconclusive'` (intermittent variant), non-positive slope midpoint fallback, or `cli/cmd/lab.go` `breakpoint` command.

Missing components:
Add tests for `inconclusive`, midpoint fallback, and Go CLI `lab breakpoint`.

Dependencies:
`lab/tests.py`, `cli/cmd/intelligence_phases_test.go`.

Recommended next action:
Add `inconclusive` and Go CLI `breakpoint` tests.

### W09 — Combined fault attribution tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`test_breakpoint_campaign_boundary_and_evidence` (`lab/tests.py:46-58`) asserts `requires_combination_in_trials is True` and checks `delay_only` (`37 ms`) vs `combined` (`62 ms`) vs `CPU` (`27 ms`).

Evidence:
- backend/apps/lab/tests.py:46-58

Execution flow:
Verifies combination attribution in Noir Lab fixture.

Runtime verification:
Passed in `manage.py test apps`.

Limitations:
Missing test case where `requires_combination_in_trials` is `False` (delay alone fails) and no multi-fault real-app tests.

Missing components:
Add `requires_combination_in_trials=False` test case.

Dependencies:
`lab/tests.py`.

Recommended next action:
Add negative attribution test (`delay_only` fails -> `requires_combination_in_trials=False`).

### W10 — Autonomous campaign tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Covered by `backend/apps/campaigns/tests.py` (11 tests) and `cli/cmd/campaign_test.go` (3 tests), testing all strategies, pause/resume/cancel, cleanup intervention, safety blocks, emergency stop, lease expiration/fencing, timeout/budgets, project isolation, and live pytest execution.

Evidence:
- backend/apps/campaigns/tests.py
- cli/cmd/campaign_test.go

Execution flow:
Exercises full orchestrator lifecycle.

Runtime verification:
Passed in `manage.py test apps` and `make -C cli test`.

Limitations:
`apps.campaigns` is omitted from `.github/workflows/verify.yml`; `campaigns/tests.py` doesn't test `TestingCampaign` running with `ML_ADAPTIVE` `adaptive_policy` attached end-to-end.

Missing components:
End-to-end test of `TestingCampaign` with `ML_ADAPTIVE` policy and CI inclusion.

Dependencies:
`campaigns/tests.py`.

Recommended next action:
Add `apps.campaigns` to CI and test live `ML_ADAPTIVE` campaign early-stopping.

### W11 — Dataset pipeline tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Covered by `backend/apps/lab/tests.py` (dataset build, validate, export, leakage injection detection) and `backend/apps/telemetry/tests.py` (causal temporal extraction, JSONL/CSV export, censoring).

Evidence:
- backend/apps/lab/tests.py:69-208
- backend/apps/telemetry/tests.py:210-318

Execution flow:
Tests leakage rejection, chronological group splitting, censoring, and CSV/JSONL export.

Runtime verification:
Passed in `manage.py test apps`.

Limitations:
Omitted from `.github/workflows/verify.yml`.

Missing components:
Include `apps.lab` and `apps.telemetry` in CI.

Dependencies:
`lab/tests.py`, `telemetry/tests.py`.

Recommended next action:
Add `apps.lab` and `apps.telemetry` to `.github/workflows/verify.yml`.

### W12 — Model registry tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
Covered by `backend/apps/ml_models/tests.py` testing registration, versioning, validation failure rejection, promotion transitions, challenger comparison, and audit events.

Evidence:
- backend/apps/ml_models/tests.py:107-265

Execution flow:
Tests lifecycle state machine and atomic champion swapping.

Runtime verification:
Passed in `manage.py test apps`.

Limitations:
Omitted from `.github/workflows/verify.yml`.

Missing components:
Include `apps.ml_models` in CI.

Dependencies:
`ml_models/tests.py`.

Recommended next action:
Add `apps.ml_models` to `.github/workflows/verify.yml`.

### W13 — Model governance tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`ml_models/tests.py` verifies `VALIDATION_FAILED` promotion blocks, SHA-256 tamper rejection, `QUARANTINED` blocks, project `403` isolation, and `prod` non-active model rejection.

Evidence:
- backend/apps/ml_models/tests.py:140-265,367-388

Execution flow:
Exercises security and lifecycle guardrails.

Runtime verification:
Passed in `manage.py test apps`.

Limitations:
Omitted from `.github/workflows/verify.yml`.

Missing components:
Add test for `AnomalyDetector` artifact integrity once `P26`/`V21` fix lands.

Dependencies:
`ml_models/tests.py`.

Recommended next action:
Add `apps.ml_models` to CI.

### W14 — Drift monitoring tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`ml_models/tests.py:235-260` verifies PSI/KS drift detection (`max_psi=7.68`, `alert='critical'`) and `POST /ml/models/<id>/monitor/`.

Evidence:
- backend/apps/ml_models/tests.py:235-260

Execution flow:
Simulates drifted inputs and verifies `ModelDriftReport` creation.

Runtime verification:
Passed in `manage.py test apps`.

Limitations:
Does not explicitly assert `auto_quarantine=True` triggering `QUARANTINED` state or `live_brier > base_brier + 0.15` degradation alert.

Missing components:
Add explicit test assertions for `auto_quarantine=True` and live Brier degradation.

Dependencies:
`ml_models/tests.py`.

Recommended next action:
Expand `ml_models/tests.py` to test `auto_quarantine=True` and Brier drop alerts.

### W15 — Model rollback tests

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`ml_models/tests.py:107-139` (`test_rollback_restores_previous_non_quarantined_champion`) verifies rollback skips quarantined models and restores prior healthy champion.

Evidence:
- backend/apps/ml_models/tests.py:107-139

Execution flow:
Exercises `rollback_to_version()` and `ModelRollbackView`.

Runtime verification:
Passed in `manage.py test apps`.

Limitations:
Omitted from `.github/workflows/verify.yml`.

Missing components:
Include `apps.ml_models` in CI.

Dependencies:
`ml_models/tests.py`.

Recommended next action:
Add `apps.ml_models` to CI.

### W16 — Security and authorization tests

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Every app tests `401`/`403` project RBAC and `users/tests.py` tests admin RBAC, **but** tests miss the `CompanyProfileSerializer` `status` self-approval escalation (`V03`), `RegisterView` email password-overwrite risk (`V01`), and WebSocket `4003` is not run in CI (`verify.yml` omits `accounts`/`users`).

Evidence:
- backend/apps/projects/test_websocket_consumer.py
- backend/apps/users/tests.py
- backend/apps/accounts/tests.py
- backend/apps/ml_models/tests.py:367-370

Execution flow:
Verifies cross-project `403` and WebSocket `4003` rejection.

Runtime verification:
Passed in `manage.py test apps`.

Limitations:
Missing regression tests for `CompanyProfileSerializer` read-only `status` and duplicate-email registration.

Missing components:
Fix `V01`/`V03` and add security regression tests in `accounts/tests.py`.

Dependencies:
`accounts/tests.py`, `users/tests.py`.

Recommended next action:
Add security regression tests after fixing `V01` and `V03`.

### W17 — CLI integration tests

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Go unit tests (`make -C cli test`) pass `25/25` across `cmd` (13 tests using `httptest.NewServer` mocks), `auth`, `config`, `detector`, `faults`, `lynx`, `telemetry` — **but** `recommend`, `sync`, `test`, `run`, `fault`, `lab breakpoint`, and `model list|inspect|approve|shadow|quarantine` have no CLI tests, and no live CLI-to-Django integration test runs in CI.

Evidence:
- cli/cmd/campaign_test.go
- cli/cmd/intelligence_phases_test.go
- cli/cmd/regression_test.go
- cli/internal/*/*_test.go

Execution flow:
Tests CLI logic with mocked HTTP servers.

Runtime verification:
Passed `25/25` via `make -C cli test`.

Limitations:
Several commands untested; no live CLI <-> Django server integration test.

Missing components:
Unit tests for `recommend`, `lab breakpoint`, `model list` and live CLI-to-Django smoke test.

Dependencies:
`go test`, `httptest`.

Recommended next action:
Add CLI tests for `recommend`, `lab breakpoint`, and `model list`.

### W18 — Frontend integration tests

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`frontend/package.json` has NO unit, component, or integration tests (`vitest`/`jest`/`playwright`/`testing-library`), only `tsc --noEmit` lint and `vite build` (which did not catch the missing `Content-Type` header bug in 3 intelligence components!).

Evidence:
- frontend/package.json:6-14 (`scripts`: no `test` script)

Execution flow:
Inspected `frontend/package.json` and `frontend/`.

Runtime verification:
TypeScript compile (`npm run lint`) passed, confirming zero type errors, but zero behavioral frontend tests exist.

Limitations:
Zero React component or API-mock integration tests.

Missing components:
Add Vitest + React Testing Library tests verifying `apiFetch` headers and error/empty/loading states.

Dependencies:
`frontend/package.json`.

Recommended next action:
Add Vitest component tests for all intelligence workspaces.

### W19 — End-to-end workflow tests

Implementation status: PARTIAL
Verification status: BLOCKED
Maturity level: L1
Intelligence type: Conventional software automation

Description:
`test/suites/` contains 5 Selenium files with only 5 tests (`test_01_user_login.py` is incomplete without clicking submit; `test_05_fault_simulation.py` never injects a fault), `test/test_experiment_engine.py` is missing from disk, and **zero** E2E tests cover intelligence workflows (`RegressionDraftReview`, `CampaignWorkspace`, `NoirLabWorkspace`, `ModelRegistryWorkspace`, `AnomalyWorkspace`, `TelemetryWorkspace`). Execution was blocked/skipped because `geckodriver` is missing and `seed_data.py` mutates `dev.sqlite3`.

Evidence:
- test/run_tests.py
- test/suites/test_01_user_login.py:1-44 (incomplete)
- test/suites/test_05_fault_simulation.py:1-36 (no fault run)
- test/README.md (mismatched docs for 48 tests)

Execution flow:
Selenium suite only touches basic home/register/dashboard UI.

Runtime verification:
`BLOCKED`/not run: `geckodriver` absent, `test_01_user_login.py` incomplete, and `seed_data.py` mutates DB.

Limitations:
No end-to-end browser coverage of any AI/intelligence workflow.

Missing components:
Playwright/Selenium E2E suite against ephemeral backend/frontend covering the 8 workflows.

Dependencies:
`selenium`, `geckodriver`/`chromedriver`.

Recommended next action:
Build a non-destructive Playwright E2E suite covering core intelligence workflows.

### W20 — Performance benchmarks

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L2
Intelligence type: Conventional software automation

Description:
Only `backend/apps/telemetry/tests.py` logs a single micro-timing (`[Telemetry Overhead Benchmark] 10-probe batch ingest duration: 127.61 ms`); there are no systematic latency, throughput, load, or memory benchmarks across the platform.

Evidence:
- backend/apps/telemetry/tests.py:145-165

Execution flow:
Measures elapsed ms of a single 10-probe ingest call inside a unit test.

Runtime verification:
Observed in `manage.py test apps` output (`127.61 ms`).

Limitations:
No regression thresholds or load benchmarks for concurrent campaigns/WebSockets/large datasets.

Missing components:
Repeatable latency/throughput benchmark suite.

Dependencies:
`pytest-benchmark` or custom benchmark script.

Recommended next action:
Add structured performance benchmarks for campaign dispatch and dataset export.

### W21 — ML inference latency benchmarks

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No test or benchmark measures `NoirPredictPredictor.predict` or `AnomalyDetector.assess` p50/p95/p99 inference latency.

Evidence:
- backend/apps/ml_models/tests.py (no latency assertions or benchmarks)

Execution flow:
Inspected `ml_models/tests.py`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Inference latency bounds are unverified under load.

Missing components:
Microbenchmark asserting `predict()` / `assess()` p95 < 5 ms.

Dependencies:
`ml_models/tests.py`.

Recommended next action:
Add inference latency microbenchmark to `ml_models/tests.py`.

### W22 — Model accuracy and quality benchmarks

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`NoirPredictTrainer` and `ml_models/tests.py` assert quality metrics (`brier_score`, `roc_auc`, `detection_recall`, `fpr`) on synthetic Noir Lab datasets, **but** no standardized multi-seed/cross-dataset benchmark suite compares model families or tracks real-world generalization.

Evidence:
- backend/apps/ml_models/tests.py:185-462

Execution flow:
Asserts `test_metrics.brier_score < constant_brier` and `detection_recall >= 0.8` on synthetic Lab splits.

Runtime verification:
Passed in `manage.py test apps`.

Limitations:
Limited to single-seed 80-row Lab test fixture.

Missing components:
Multi-seed, multi-architecture accuracy benchmark suite.

Dependencies:
`ml_models/tests.py`, `LabDatasetVersion`.

Recommended next action:
Add multi-seed benchmark across all 7 scenarios and unseen variants.

### W23 — Adaptive versus fixed execution benchmarks

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Statistical prediction

Description:
`AdaptivePolicySimulator` (`ml_models/simulator.py`) benchmarks adaptive vs fixed-attempt savings (`48.75%` in test, `37.19%` / `40.72%` in `dev.sqlite3`) on synthetic Lab sequences (`ml_models/tests.py:265-292`), **but** no real-world campaign A/B benchmark exists.

Evidence:
- backend/apps/ml_models/simulator.py:13-128
- backend/apps/ml_models/tests.py:265-292

Execution flow:
Offline replay benchmark on Lab dataset.

Runtime verification:
Passed in `manage.py test apps` (`savings_percent=48.75`, `failures_missed=0`).

Limitations:
Synthetic Lab sequences with `attempts_independent=True` only.

Missing components:
Real-world adaptive vs fixed benchmark on non-synthetic test suites.

Dependencies:
`AdaptivePolicySimulator`.

Recommended next action:
Benchmark adaptive policy savings on real `TelemetryDatasetExport` histories.

### W24 — Search efficiency benchmarks

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
`breakpoint_campaign.py` bounds grid search to `<= 41` steps and achieves 5 steps on default `healthy_v1`, **but** no benchmark compares linear-interpolation vs pure binary-search vs grid sweep efficiency across variants and noise levels.

Evidence:
- noir-lab/breakpoint_campaign.py
- backend/apps/lab/tests.py:46-68 (tests correctness, not step-count efficiency benchmark)

Execution flow:
Inspected `lab/tests.py` and `breakpoint_campaign.py`.

Runtime verification:
Confirmed by static inspection.

Limitations:
No search-efficiency comparison metrics.

Missing components:
Benchmark comparing linear prediction step counts vs binary/exhaustive sweep across all 6 Lab variants.

Dependencies:
`breakpoint_campaign.py`.

Recommended next action:
Add search step-count benchmark across variants and `limit_ms` settings.

### W25 — Fault detection coverage benchmarks

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No benchmark quantifies what fraction of injected real/simulated defects are caught by `AnomalyDetector`, `FindingDetector`, or approved regression suites.

Evidence:
- backend/apps/ml_models/tests.py (tests single-run detection recall only)
- backend/apps/lab/tests.py

Execution flow:
Inspected all test suites.

Runtime verification:
Confirmed by static inspection.

Limitations:
Fault-detection coverage across defect classes is unmeasured systematically.

Missing components:
Cross-variant fault-detection coverage matrix benchmark.

Dependencies:
`LabExperimentRunner`, `AnomalyDetector`.

Recommended next action:
Add a coverage matrix benchmark across all 6 Lab variants x 7 scenarios.

### W26 — Failure discovery efficiency benchmarks

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No benchmark measures time-to-first-failure or attempts-to-failure across `ExperimentRecommendationsView`, `PullRequestTestSelection`, or `TestingCampaign` strategies.

Evidence:
- backend/apps/campaigns/tests.py
- backend/apps/projects/test_ai_recommendations.py

Execution flow:
Inspected campaign and recommendation test files.

Runtime verification:
Confirmed by static inspection.

Limitations:
Failure-discovery efficiency is unmeasured.

Missing components:
Simulation benchmark comparing random vs prioritized test/experiment ordering.

Dependencies:
`pr_selection.py`, `templates.py`, `strategies.py`.

Recommended next action:
Add failure-discovery efficiency evaluation on historical JUnit/Lab datasets.

### W27 — Synthetic versus real-world evaluation

Implementation status: NOT_PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L0
Intelligence type: Not applicable

Description:
No experiment or test evaluates how models trained on synthetic Noir Lab datasets transfer to real-world application telemetry.

Evidence:
- backend/apps/ml_models/tests.py
- dev.sqlite3

Execution flow:
Inspected `ml_models/` and `dev.sqlite3`.

Runtime verification:
Confirmed by static inspection.

Limitations:
Sim-to-real transfer gap is completely unknown.

Missing components:
Evaluation script/test scoring Lab-trained `Noir-Predict`/`Noir-Detect` on `TelemetryDatasetExport` from real projects.

Dependencies:
`NoirPredictPredictor`, `AnomalyDetector`, `TelemetryDatasetExport`.

Recommended next action:
Run sim-to-real transfer evaluation on real project telemetry.

### W28 — Reproducible benchmark execution

Implementation status: PARTIAL
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
Seeded unit tests (`manage.py test apps` and `python3 noir-lab/breakpoint_campaign.py`) execute deterministically and reproducibly, **but** there is no dedicated reproducible ML/reliability benchmark runner script.

Evidence:
- backend/apps/ml_models/tests.py
- noir-lab/breakpoint_campaign.py

Execution flow:
Unit-test-embedded evaluations (`Phase 11`/`13`/`14`) reproduce consistently.

Runtime verification:
Passed in `manage.py test apps` and `python3 noir-lab/breakpoint_campaign.py`.

Limitations:
No standalone `benchmarks/` suite emitting standardized JSON/Markdown benchmark artifacts.

Missing components:
Dedicated `benchmarks/` runner script.

Dependencies:
`LabExperimentRunner`, `ml_models`.

Recommended next action:
Extract Phase 11–14 benchmarks into a repeatable `benchmarks/` runner.

### W29 — CI-integrated automated verification

Implementation status: PARTIAL
Verification status: STATIC_VERIFIED
Maturity level: L2
Intelligence type: Conventional software automation

Description:
`.github/workflows/verify.yml` runs on PRs and before AWS/Vercel deploys, executing `makemigrations --check`, `manage.py test apps.projects`, `make -C cli test build`, and `frontend` `lint`/`build` — **but it omits** `apps.intelligence`, `apps.campaigns`, `apps.telemetry`, `apps.lab`, `apps.ml_models`, `apps.accounts`, `apps.users`, `apps.cli`, and any E2E/frontend tests!

Evidence:
- .github/workflows/verify.yml:21-30
- .github/workflows/deploy-backend-aws.yml:15-16

Execution flow:
CI gates merges and releases only on `apps.projects`, Go CLI, and frontend build.

Runtime verification:
Inspected `.github/workflows/verify.yml` directly.

Limitations:
All Phase 7–14 AI/ML/Campaign/Lab/Telemetry tests can break without failing CI!

Missing components:
Change `.github/workflows/verify.yml:22` from `python manage.py test apps.projects` to `python manage.py test apps`.

Dependencies:
GitHub Actions.

Recommended next action:
Update `.github/workflows/verify.yml` immediately to run `python manage.py test apps`.


---

## Section 5 — AI Model Inventory

| Model | Purpose | Algorithm | Training | Inference | Evaluation | Deployment | Integration | Status |
|---|---|---|---|---|---|---|---|---|
| **Noir-Predict** | Next-attempt failure probability prediction | `sklearn.linear_model.LogisticRegression` + 1D `PlattCalibrator` (`C` grid `0.1..5.0`) | `PRESENT` (`ml_models/predict_pipeline.py:187-368`, trains on `LabDatasetVersion` only) | `PRESENT` (pure-NumPy CPU dot product + sigmoid, `predict_pipeline.py:371-515`) | `PRESENT` (`brier_score`, `log_loss`, `ece`, `roc_auc`, `pr_auc` + 4 baselines on `test` & `unseen_variant`) | `PRESENT` (`RegisteredModel #6` `dormcare-predict v3` `ACTIVE` champion in `dev.sqlite3`) | `PARTIAL` (wired into `TestingCampaign` via `AdaptiveDecisionArbiter` & `/ml/models/predict/`, **disconnected** from `LoopReview` / `noir regression --ai-loop` and unreachable via `CampaignCreateSerializer`) | `PARTIAL` (Real ML, Lab-trained only) |
| **Noir-Detect** | Multivariate & contextual anomaly detection | `sklearn.ensemble.IsolationForest` (60 trees) + per-context MAD/IQR statistical rules | `PRESENT` (`ml_models/detect_pipeline.py:57-249`, zero-variance jitter fix, trains on Lab normal rows) | `PRESENT` (pure-NumPy tree path-depth scoring `artifacts.py:42-85` + MAD z-scores) | `PARTIAL` (`threshold_score`, `fpr`, `detection_recall` computed on `cal` and duplicated into `test_metrics`; lacks `precision`/`FNR`/independent test split) | `PRESENT` (`RegisteredModel #8` `dormcare-detect v5` `ACTIVE` champion in `dev.sqlite3`) | `PRESENT` (runs live in `CampaignOrchestrator.submit_attempt_result` & `/ml/anomalies/`; vetoes early stop at `severity >= 0.75`) | `PARTIAL` (Real ML, Lab-trained only) |
| **Noir-Diagnose** | Failure category & root-cause classification | None (`Capability.NOIR_DIAGNOSE` mapped to `DeterministicUnavailableProvider`; heuristics in `RootCauseIndicator`) | `NOT_PRESENT` | `NOT_PRESENT` | `NOT_PRESENT` | `NOT_PRESENT` | `NOT_PRESENT` (rule-based `RootCauseIndicator` runs only on `FaultInjection` reports) | `NOT_PRESENT` |
| **Noir-Plan** | Intelligent experiment planning & selection | None (`Capability.NOIR_PLAN` mapped to `DeterministicUnavailableProvider`; deterministic rules in `templates.recommend_chaos_experiments` & `pr_selection.py`) | `NOT_PRESENT` | `NOT_PRESENT` | `NOT_PRESENT` | `NOT_PRESENT` | `PARTIAL` (deterministic coverage/recovery gap recommendations via `/experiment-recommendations/`) | `NOT_PRESENT` (Deterministic heuristics only) |
| **Noir-Explore** | Fault-intensity breaking-point discovery | 1D Secant Linear Interpolation + Endpoint Bracketing + Midpoint Binary Fallback (`noir-lab/breakpoint_campaign.py`) — **NOT an ML model** | `N/A` (non-parametric per-run numerical search) | `PRESENT` (per-run in-process search on `LabApplicationState`, `breakpoint_campaign.py:11-111`) | `PRESENT` (2-seed repeat agreement + baseline/recovery + delay-only control) | `PARTIAL` (`LabBreakpointView` API + uncommitted `cli/cmd/lab.go`; absent in prebuilt `cli/noir`) | `DISCONNECTED` from `intelligence.controller` (`EXPLORE_FAULT_PARAMETER` gated off) and real Docker apps | `PARTIAL` (Numerical search, Lab-only) |
| **Noir-Learn** | Continuous dataset refresh, drift retraining & controlled promotion | None (`Capability.NOIR_LEARN` only a string constant in `intelligence/contracts.py:20` & docstring in `registry.py:1`) | `NOT_PRESENT` | `NOT_PRESENT` | `NOT_PRESENT` | `NOT_PRESENT` | `NOT_PRESENT` (only manual on-demand `POST /ml/models/<id>/monitor/` PSI/KS drift checks exist) | `NOT_PRESENT` |

---

## Section 6 — Intelligence Taxonomy

1. **External LLM-Powered Functionality**: **None (0%).** No OpenAI, Anthropic, Gemini, Groq, or Ollama SDKs or HTTP calls exist anywhere in runtime code.
2. **Local Generative AI**: **None (0%).** No local GGUF/ONNX/Transformers/Ollama text or code generation models exist. Regression draft text and pytest stubs are 100% deterministic Python string templates (`intelligence/templates.py`, `regression_execution.py:33-42`).
3. **Classical Machine Learning** *(genuinely learns parameters from data)*:
   - `Noir-Predict`: `sklearn.linear_model.LogisticRegression` + `PlattCalibrator` (`ml_models/predict_pipeline.py`, `calibration.py`), learning feature coefficients and sigmoid calibration weights from `LabDatasetVersion` partitions.
   - `Noir-Detect`: `sklearn.ensemble.IsolationForest` (`ml_models/detect_pipeline.py`), learning random split tree structures from verified normal `LabDatasetVersion` telemetry.
4. **Deep Learning**: **None (0%).** No PyTorch, TensorFlow, JAX, or neural network architectures exist.
5. **Statistical Prediction** *(estimates parameters/bounds from sample distributions without gradient/tree training)*:
   - `AnomalyBaseline` MAD/IQR/mean/std contextual estimators (`detect_pipeline.py:88-132`).
   - `evaluate_statistical_evidence` time-uniform alpha-spending binomial upper risk bound (`statistical_evidence.py:34-114`).
   - `ConstantProbabilityBaseline`, `HistoricalFrequencyBaseline`, `BetaBinomialStatisticalBaseline` (`baselines.py`).
   - `compute_psi` (8-bin PSI) and `compute_ks_test` (2-sample KS test) (`drift.py`).
   - `MetricsAggregator` / `computeDistribution` sample-gated percentiles & 3-sigma anomaly checks (`chaos_reporting.py`, `experiment.go`).
6. **Numerical Search & Optimization**:
   - `noir-lab/breakpoint_campaign.py`: 1D secant linear interpolation + endpoint bracketing + midpoint binary search over a 10 ms `network_delay` grid (`Noir-Explore` in Lab).
7. **Deterministic Rule-Based Intelligence**:
   - `NoirPolicyEngine` (`intelligence/policies.py`) safety/budget/outcome precedence.
   - `AdaptiveDecisionArbiter` hard overrides, rollout stage gates, age/env gates, and anomaly veto (`adaptive_engine.py`).
   - `FAULT_TEMPLATES` & `SUPPORTED_REQUIREMENT_TEMPLATES` (`intelligence/templates.py`) and `recommend_chaos_experiments`.
   - `FindingDetector`, `HypothesisEvaluator`, `RootCauseIndicator`, `RecommendationEngine`, `CollectiveReportAggregator` (`chaos_reporting.py`).
   - `PullRequestTestSelectionView` glob + 30-day failure ranking (`pr_selection.py`) and `FlakyCandidates` (`case_history.py`).
   - `Lynx` weighted technology/framework scorer (`cli/internal/lynx/`).
8. **Autonomous Orchestration**:
   - `CampaignOrchestrator` (`campaigns/coordinator.py`), `ExecutionBudgetManager`, `CampaignSafetyEngine`, `strategies.py`, and CLI runner polling (`cli/cmd/campaign.go`).
9. **Supporting ML Infrastructure**:
   - `LabExperimentRunner`, `LabDatasetBuilder`, `validate_records_no_leakage`, `TemporalFeatureExtractor`, `TelemetryIngestionPipeline`, `otel.py`, `RegisteredModel`, `ModelPromotionEvent`, `ShadowPredictionRecord`, `ModelDriftReport`.
10. **Conventional Software Automation**:
   - Go CLI Docker/netem/stress/stop/restart executors (`cli/internal/faults/`, `docker/manager.go`), JWT auth/RBAC, WebSocket log streaming (`consumers.py`), JUnit XML parser, React UI, CI/CD workflows.

*Summary of Genuine Learning:* Only **`Noir-Predict`** (`LogisticRegression` + `PlattCalibrator`) and **`Noir-Detect`** (`IsolationForest`) genuinely learn parameters from dataset observations, and both currently train exclusively on synthetic Noir Lab datasets (`LabDatasetVersion`). Every other "intelligent" capability in Noir is statistical, numerical search, or deterministic rule-based engineering.

---

## Section 7 — Actual Intelligence Architecture

```mermaid
flowchart TB
    subgraph ClientLayer["Clients & UI"]
        FE["React 19 Frontend<br/>(ProjectAnalyticsPage, ProjectDetail, ChaosReport)"]
        CLI["Go CLI (cli/cmd/)<br/>(fault, regression, recommend, campaign, lab, model, policy, anomaly)"]
    end

    subgraph ExternalAI["External AI Providers"]
        EXT["OpenAI / Gemini / Groq / Ollama<br/>(ZERO SDKs / ZERO calls)"]
    end

    subgraph BackendCore["Django 6.1 + Daphne Backend"]
        API["DRF REST & Channels WS<br/>(JWT + Project RBAC)"]
        TPL["Deterministic Templates<br/>(intelligence/templates.py, requirements.py, regression_drafts.py)"]
        CHAOS["Chaos Reporting Engine<br/>(projects/chaos_reporting.py)"]
        PR["PR Selection & Case History<br/>(pr_selection.py, case_history.py)"]
        P7["Phase 7 Controller & Policy<br/>(intelligence/controller.py, policies.py)"]
        CAMP["Campaign Orchestrator<br/>(campaigns/coordinator.py, budget.py, safety.py)"]
        TELEM["Telemetry & OTel Pipeline<br/>(apps/telemetry/)"]
        LAB["Noir Lab Runner & Dataset Builder<br/>(apps/lab/runner.py, dataset_builder.py)"]
        MLTRAIN["ML Trainers<br/>(NoirPredictTrainer, NoirDetectTrainer)"]
        REG["Model Registry & Drift Monitor<br/>(RegisteredModel, registry.py, monitoring.py)"]
        ARB["AdaptiveDecisionArbiter & AnomalyDetector<br/>(adaptive_engine.py, detect_pipeline.py)"]
    end

    subgraph Targets["Execution Targets & Fixtures"]
        DOCKER["Real Docker Containers<br/>(tc netem, stress-ng, stop/restart, HTTP probes)"]
        SHOP["Noir Lab Shop Fixture<br/>(noir-lab/applications/shop_service.py)"]
        BP["Breakpoint Runner<br/>(noir-lab/breakpoint_campaign.py)"]
    end

    FE -->|"REST + WS (NOTE: 3 ML/Lab workspaces omit Content-Type on POST)"| API
    CLI -->|"REST HTTP"| API
    CLI -->|"Real Docker chaos & host pytest"| DOCKER

    API --> TPL
    API --> CHAOS
    API --> PR
    API --> P7
    API --> CAMP
    API --> TELEM
    API --> LAB
    API --> MLTRAIN
    API --> REG

    LAB -->|"HTTP workload"| SHOP
    LAB -->|"writes"| TELEM
    LAB -->|"LabDatasetVersion"| MLTRAIN
    MLTRAIN --> REG
    REG -->|"ACTIVE champion"| ARB
    CAMP -->|"ingests"| TELEM
    CAMP -->|"live inference & anomaly check"| ARB

    API -->|"LabBreakpointView"| BP
    BP -->|"in-process _simulate_dependency"| SHOP

    EXT -.->|"NOT USED (100% offline local)"| TPL
    P7 -.->|"DISCONNECTED (uses DeterministicUnavailableProvider only)"| ARB
    TELEM -.->|"DISCONNECTED (TelemetryDatasetExport not wired to ML trainers)"| MLTRAIN
    CAMP -.->|"BROKEN CLI/API WIRING (CampaignCreateSerializer drops execution_mode & adaptive_policy)"| ARB
    BP -.->|"DISCONNECTED (Noir Lab only; not connected to Docker or TestingCampaign)"| DOCKER
    REG -.->|"MISSING (Noir-Learn automated retraining absent)"| MLTRAIN
    CHAOS -.->|"MISSING (Noir-Diagnose & Noir-Plan ML models absent)"| MLTRAIN
```

---

## Section 8 — End-to-End Workflow Audit

### Workflow 1: Regression generation
`Failed experiment → Evidence extraction → Draft generation → Schema validation → Human review → Approval → Test execution → Result persistence`
- **Completed stages:** Failed `FaultInjection` criterion check → report evidence extraction (`TestDraftView.post`) → deterministic template generation (`generate_fault_criterion_draft`) → `DraftContent` schema validation → frontend `CriterionEditor` (`PATCH` with optimistic locking) → `RegressionPilotView` preview + SHA-256 `approve` (`ApprovedRegressionTest`) → CLI `noir regression` / `noir campaign run` digest check + host `pytest` → `TestRun` + `RegressionExecution` persistence.
- **Missing / Disconnected stages:** No draft rejection/regeneration endpoint (`A11`); no automatic verification upon approval (`A17`); host `pytest` is unsandboxed (`A21`); non-template faults return `400 unsupported_fault_template` and arbitrary NL requirements return `400 structured_input_required`.
- **Runtime verification:** Verified end-to-end via `test_regression_drafts.py`, `test_requirements.py`, `test_regression_execution.py`, and `cli/cmd/regression_test.go`.
- **Overall status:** `PRESENT (Deterministic Template-Based)` — operational with known template and sandboxing scope limits.

### Workflow 2: Adaptive execution
`Regression execution → Telemetry collection → Risk estimation → Policy evaluation → Repeat or stop → Decision history`
- **Completed stages:**
  - *Path A (`noir regression --adaptive/--ai-loop` -> `LoopReview`):* Executes pytest, ingests runner telemetry (`/telemetry/ingest/`), evaluates `NoirPolicyEngine` (`STOP_FAILURE`/`STOP_EXECUTION_ERROR`/`CONTINUE`/`STOP_BUDGET_EXHAUSTED`), persists `ExecutionDecision` + `RegressionExecution.insight`.
  - *Path B (`TestingCampaign` -> `CampaignOrchestrator` -> `AdaptiveDecisionArbiter`):* Executes attempt, ingests telemetry, runs `TemporalFeatureExtractor` + `AnomalyDetector` + `NoirPredictPredictor`/`evaluate_statistical_evidence`, enforces safety overrides, emits `STOP_SUFFICIENT_EVIDENCE` or `CONTINUE`, persists `AdaptiveDecisionRecord` + `ExecutionDecision`.
- **Exact failure / disconnection points:**
  - Path A's `DeterministicExecutionController` is **disconnected** from `ml_models` (`model_available=False` always) and passes empty `TelemetrySnapshot()`.
  - Path B's `CampaignCreateSerializer` omits `execution_mode`, `adaptive_policy`, and `pinned_model`, so users cannot enable `ML_ADAPTIVE` or `STATISTICAL_ADAPTIVE` via REST API, CLI (`--mode`), or `CampaignWorkspace.tsx`.
  - `coordinator.py:861-869` omits `attempt_number`, `current_timeout_count`, and `current_throughput_rps` when building inference features.
- **Overall status:** `PARTIAL` — works in backend unit tests/ORM-configured campaigns, but disconnected in `noir regression --ai-loop` and blocked from normal API/CLI campaign creation.

### Workflow 3: Model training
`Lab or real execution → Telemetry → Dataset → Feature preparation → Training → Evaluation → Registry → Approval → Deployment → Inference`
- **Completed stages (Lab path):** `LabExperimentRunner` → `TelemetryIngestionPipeline` → `LabDatasetBuilder` (leakage check + chronological split) → `NoirPredictTrainer` / `NoirDetectTrainer` (`NoirPredictVectorizer`, `LogisticRegression`/`IsolationForest`, `PlattCalibrator`) → Evaluation (`test_metrics`, baselines) → `RegisteredModel` (`VALIDATED`) → `APPROVED` → `SHADOW_DEPLOYED` → `ACTIVE` champion → live inference via `ModelPredictView`, `AnomalyDetector`, `AdaptiveDecisionArbiter`.
- **Exact failure / disconnection points:**
  - **Real execution path disconnected:** `TelemetryDatasetExport` cannot be passed to `ModelTrainView`; models only train on synthetic Noir Lab data.
  - `NoirDetectTrainer` duplicates `calibration_metrics` into `test_metrics` (`detect_pipeline.py:237`) without scoring `test_recs`.
  - Frontend `ModelRegistryWorkspace.tsx` & `NoirLabWorkspace.tsx` POST actions fail with DRF HTTP `415` due to missing `Content-Type: application/json`.
  - `noir model list` hides `Noir-Detect` by default due to shared `capability` variable bug.
- **Overall status:** `PARTIAL` — complete and verified for Noir Lab synthetic datasets via backend API/CLI; disconnected for real-application training and broken in frontend mutation buttons.

### Workflow 4: Anomaly detection
`Application execution → Telemetry → Baseline → Model inference → Anomaly score → Anomaly event → Investigation`
- **Completed stages:** `TestingCampaign` attempt completion / `POST /ml/anomalies/` → `TemporalFeatureExtractor` + attempt metrics → `AnomalyBaseline` lookup + `IsolationForest` scoring → normalized `severity_score` → deduplicated `AnomalyEvent` (`DETECTED`/`ONGOING`) + `anomaly_severity >= 0.75` early-stop veto → `acknowledge`/`resolve`/`dismiss` via API/CLI.
- **Exact failure / disconnection points:**
  - Not triggered on `noir regression`, `noir test`, or `FaultInjection` runs.
  - Real campaign test IDs (`test_noir_draft_*`) have no matching `AnomalyBaseline` (only `lab::*` baselines are auto-built by `NoirDetectTrainer`).
  - `AnomalyWorkspace.tsx` `handleAction` fails in browser with HTTP `415` (missing `Content-Type`).
  - **Investigation stage missing:** Detecting an anomaly does not launch autonomous root-cause investigation or diagnostic runs (`Noir-Diagnose` absent).
- **Overall status:** `PARTIAL` — live detection & veto work in campaigns/API, but investigation stage and UI actions are incomplete/broken.

### Workflow 5: Breakpoint discovery
`Baseline → Initial fault settings → Repeated trials → Numerical prediction → Interval refinement → Boundary identification → Combination attribution → Recovery validation → Stored report`
- **Completed stages:** Fresh `LabApplicationState` baseline probe (`2.0 ms`) → `delay=0` CPU control (`27.0 ms`) & `max_delay_ms=240` upper bound (`87.0 ms`) → 2 seeded trials (`42`, `43`) → secant linear interpolation (`140 ms` -> `130 ms`) with midpoint fallback → adjacent boundary `(130 ms, 140 ms)` (`59.5 ms` vs `62.0 ms`) → delay-only control at `140 ms` (`37.0 ms`) setting `requires_combination_in_trials=True` → per-trial recovery check (`2.0 ms`) → `TestRun` persistence in `LabBreakpointView`.
- **Exact failure / disconnection points:**
  - Operates solely on in-process synthetic `LabApplicationState._simulate_dependency` (no real HTTP traffic windows, no real Docker faults, no host metrics).
  - Prebuilt `./cli/noir` binary lacks `lab breakpoint` (`go run . lab breakpoint` required).
  - Zero frontend visualization in `NoirLabWorkspace.tsx`.
- **Overall status:** `PRESENT (Noir Lab In-Process)` / `NOT_PRESENT (Real Apps & UI)`.

### Workflow 6: Autonomous reliability investigation
`Campaign objective → Experiment planning → Fault injection → Observation → Diagnosis → Adaptive next experiment → Regression generation → Verification → Final report`
- **Completed stages:** `TestingCampaign` creates objective + pre-approved `CampaignTestItem`s → runner polls `/dispatch/` → runs pinned pytest + telemetry ingest + `AnomalyDetector` + `AdaptiveDecisionArbiter` (`STOP_SUFFICIENT_EVIDENCE` / `CONTINUE`) → `CampaignReport`.
- **Missing / Disconnected stages:**
  - Experiment planning (`Noir-Plan`) is absent from campaigns (user supplies static approved tests).
  - Fault injection is NOT executed by `noir campaign run` (only `ActiveFaultLease` cleanup verification flags exist).
  - Diagnosis (`Noir-Diagnose`) is absent from campaigns.
  - Adaptive selection of *different* follow-up experiments (`NEXT_TEST`, `RUN_DIAGNOSTIC_TEST`) is absent.
  - Autonomous regression draft generation on failure (`L18`) is absent.
- **Overall status:** `PARTIAL` — campaign execution & adaptive test repetition work, but autonomous planning, diagnosis, fault execution, and closed-loop draft generation are disconnected/absent.

### Workflow 7: Continuous learning
`New observations → Dataset refresh → Drift detection → Retraining → Model evaluation → Champion comparison → Controlled promotion`
- **Completed stages:** New runs write `TelemetryObservation`/`ShadowPredictionRecord` → manual `POST /ml/models/<id>/monitor/` runs PSI/KS drift & live Brier (`ModelDriftReport`) with optional `auto_quarantine` → manual `POST /ml/models/compare/` compares challenger vs champion → atomic `transition_model_state` promotes with SHA-256 verification.
- **Exact failure / disconnection points:**
  - **Dataset refresh (`Q22`) missing:** No job adds new observations into a trainable dataset.
  - **Drift-triggered / scheduled retraining (`Q18`, `Q19`, `Q20`, `Q25`) missing:** `Noir-Learn` does not exist.
  - `ShadowPredictionRecord.observed_outcome` is not auto-backfilled during campaigns (`Q06`).
  - `compare_champion_vs_challenger` is not enforced before `ACTIVE` promotion (`Q24`).
- **Overall status:** `NOT_PRESENT` (as an automated continuous loop; only manual monitoring, manual comparison, and manual promotion exist).

### Workflow 8: Intelligent test selection
`Git changes → Changed files → Test mapping → Risk estimation → Test recommendation → Selected test execution → Outcome measurement`
- **Completed stages:** `noir recommend --base <rev>` runs `git diff` → loads `noir.test-map.json` → `POST /test-selection/` maps globs + ranks by 30-day `TestCaseResult` failures + computes `explanation` → persists `PullRequestTestSelection` → retrospectively computes `missed_failures` & `estimated_runtime_saved_percent` when head-commit JUnit XML is imported (`selection_payload`).
- **Exact failure / disconnection points:**
  - **Selected test execution missing (`H12`):** `noir recommend` only prints JSON and does not run the selected tests.
  - **Risk estimation (`H09`):** Uses 30-day failure counts only (not `Noir-Predict` or dependency graphs).
  - **CI/PR integration missing (`H15`, `H16`, `U18`):** Not wired into GitHub Actions or PR workflows.
- **Overall status:** `PARTIAL` — mapping, ranking, persistence, UI display, and retrospective evaluation work; automated execution and CI/PR integration are missing.

---

## Section 9 — CLI Command Inventory

### Category S Intelligence & Reliability Commands (`cli/cmd/`)

| Command | Registered (`root.go` / parent) | Actual Functionality | Flags / Args | Auth / Project Req | Backend Endpoint | `--json` Support | Tests & Runtime Status |
|---|---|---|---|---|---|---|---|
| `noir sync` | `root.go:48` (`sync.go:19-112`) | Profiles stack via `lynx` + discovers Docker containers + syncs profile | `-p/--path` | Yes + connected | `POST /api/project/{code}/profile/` | No | Static-verified (`lynx` unit tests pass; no `sync_test.go`) |
| `noir test` | `root.go:45` (`test.go:19-123`) | Runs detected/custom test command; **BUG: omits `'status'`** so failed runs save as `passed` | `-c/--command` | Optional | `POST /api/project/test-runs/` | No | Static-verified (`detector` tests pass; no `test_test.go`) |
| `noir regression` | `regression.go:454` | Verifies SHA-256 approved pytest file, runs pytest JUnit, records run + telemetry | `<source-id> <idx> <rev> <file>`, `--requirement`, `--environment`, `--series`, `--attempt`, `--command`, `--adaptive`, `--ai-loop` | Yes + connected + Git + pytest | `GET/POST .../test-drafts/{idx}/pilot/`, `POST .../telemetry/ingest/` | Partial (prints review JSON) | `VERIFIED_TESTS` (`regression_test.go`: 7/7 pass) |
| `noir regression --ai-loop` | `regression.go:390-453` | Alias for `--adaptive <1..20>`; loops calling `LoopReview` (Phase 7 deterministic only) | `--ai-loop <1..20>` | Same | `POST .../pilot/review/` | Prints review JSON | `VERIFIED_TESTS` (`regression_test.go`) |
| `noir recommend` | `recommend.go:72` | Diffs Git `<base>...HEAD` against `noir.test-map.json`, ranks tests (errors on empty diff; doesn't execute) | `--base` (req), `--environment` | Yes + connected + Git | `POST /api/project/{id}/test-selection/` | Always JSON | Static-verified (no Go unit tests for `recommend.go`) |
| `noir campaign` (`create\\|run\\|status\\|pause\\|resume\\|cancel\\|report`) | `campaign.go:474` | Full lease-based campaign worker + lifecycle controls; **BUG: `create --mode` dropped by backend serializer** | `--json`, `create` flags (`--name`, `--approvals`, `--mode`, etc.), `run` flags (`--tests-dir`, `--command`, `--runner-id`, `--start`) | Yes + connected (`run` needs Git + pytest) | `/api/project/{id}/campaigns/...` | Yes (`report` always JSON) | `VERIFIED_TESTS` (`campaign_test.go` + `intelligence_phases_test.go`) |
| `noir policy inspect` | `ml_commands.go:262-278` | Fetches adaptive policies, recent decisions, and simulations | `--json` (ignored; always JSON) | Yes + connected | `GET /api/project/{id}/ml/policies/` | Always JSON | `VERIFIED_TESTS` (registration tested; backend tested) |
| `noir policy simulate` | `ml_commands.go:233-260` | Replays `LabDatasetVersion` offline comparing adaptive vs fixed budget | `--mode`, `--dataset-id`, `--json` | Yes + connected | `POST /api/project/{id}/ml/policies/simulate/` | Yes | `VERIFIED_TESTS` (registration tested; backend tested) |
| `noir lab scenarios` | `lab.go:20-53` | Lists Noir Lab variants, scenarios, and execution profiles | `--json` | Yes + connected | `GET /api/project/{id}/lab/scenarios/` | Yes | `VERIFIED_TESTS` |
| `noir lab run` | `lab.go:57-96` | Runs isolated Noir Lab experiment matrix on backend | `--profile`, `--environment`, `--variants`, `--scenarios`, `--seed`, `--timeout`, `--json` | Yes + connected | `POST /api/project/{id}/lab/campaigns/` | Yes | `VERIFIED_TESTS` (`TestLabRunTimeoutFlagAndClientSetTimeout`) |
| `noir lab breakpoint` | `lab.go:205-238` *(uncommitted)* | Runs Noir Lab 1D breakpoint campaign; **absent from stale prebuilt `./cli/noir` binary** | `--variant`, `--limit-ms`, `--workers`, `--max-delay-ms`, `--seed`, `--json` | Yes + connected | `POST /api/project/{id}/lab/breakpoint/` | Yes | `VERIFIED_RUNTIME` via `go run . lab --help`; backend tested; no Go unit test |
| `noir lab dataset build` | `lab.go:105-137` | Builds leakage-checked versioned ML dataset from Lab runs | `--name`, `--environment`, `--unseen-variant`, `--seed`, `--json` | Yes + connected | `POST /api/project/{id}/lab/datasets/` | Yes | `VERIFIED_TESTS` |
| `noir lab dataset validate` | `lab.go:139-158` | Re-runs leakage & schema validation on dataset | `<dataset-id>`, `--json` | Yes + connected | `POST /api/project/{id}/lab/datasets/{id}/validate/` | Yes | `VERIFIED_TESTS` |
| `noir lab dataset export` | `lab.go:160-183` | Exports dataset in `jsonl` or `csv` | `<dataset-id>`, `--format`, `--json` | Yes + connected | `GET /api/project/{id}/lab/datasets/{id}/export/` | Yes | `VERIFIED_TESTS` |
| `noir lab report` | `lab.go:185-202` | Lists dataset manifests (prints raw JSON array) | `--json` (always JSON) | Yes + connected | `GET /api/project/{id}/lab/datasets/` | Always JSON | `STATIC_VERIFIED` (not in `intelligence_phases_test.go`) |
| `noir model train` | `ml_commands.go:48-81` | Trains `Noir-Predict` or `Noir-Detect` on Lab dataset | `--capability`, `--name`, `--dataset-id`, `--json` | Yes + connected | `POST /api/project/{id}/ml/models/train/` | Yes | `VERIFIED_TESTS` |
| `noir model list` | `ml_commands.go:25-46` | Lists registered models; **BUG: shared `capability` var defaults filter to `Noir-Predict`**, hiding `Noir-Detect`! | `--capability`, `--json` (always JSON) | Yes + connected | `GET /api/project/{id}/ml/models/` | Always JSON | `STATIC_VERIFIED` (`BROKEN` default filter) |
| `noir model inspect` | `ml_commands.go:83-100` | Displays metrics, calibration, events, and drift reports | `<model-id>`, `--json` (always JSON) | Yes + connected | `GET /api/project/{id}/ml/models/{id}/` | Always JSON | `STATIC_VERIFIED` |
| `noir model approve` | `ml_commands.go:128` | Transitions `VALIDATED -> APPROVED` | `<model-id>`, `--json` | Yes + connected | `POST /api/project/{id}/ml/models/{id}/transition/` | Yes | `STATIC_VERIFIED` |
| `noir model shadow` | `ml_commands.go:129` | Transitions `APPROVED -> SHADOW_DEPLOYED` | `<model-id>`, `--json` | Yes + connected | `POST /api/project/{id}/ml/models/{id}/transition/` | Yes | `STATIC_VERIFIED` |
| `noir model deploy` | `ml_commands.go:130` | Promotes `APPROVED`/`SHADOW_DEPLOYED` to `ACTIVE` champion | `<model-id>`, `--json` | Yes + connected | `POST /api/project/{id}/ml/models/{id}/transition/` | Yes | `VERIFIED_TESTS` |
| `noir model monitor` | `ml_commands.go:195-221` | Computes PSI/KS drift & live shadow calibration | `<model-id>`, `--auto-quarantine`, `--json` | Yes + connected | `POST /api/project/{id}/ml/models/{id}/monitor/` | Yes | `VERIFIED_TESTS` |
| `noir model compare` | `ml_commands.go:134-162` | Evaluates challenger vs champion (`Noir-Predict`) | `<challenger-id>`, `--champion-id`, `--json` | Yes + connected | `POST /api/project/{id}/ml/models/compare/` | Yes | `VERIFIED_TESTS` |
| `noir model quarantine` | `ml_commands.go:131` | Quarantines degraded/invalid model | `<model-id>`, `--json` | Yes + connected | `POST /api/project/{id}/ml/models/{id}/transition/` | Yes | `STATIC_VERIFIED` |
| `noir model rollback` | `ml_commands.go:164-193` | Rolls back to previous non-quarantined healthy champion | `[model-id]`, `--capability`, `--json` | Yes + connected | `POST /api/project/{id}/ml/models/rollback/` | Yes | `VERIFIED_TESTS` |
| `noir anomaly list` | `ml_commands.go:290-307` | Lists `AnomalyEvent`s and baseline counts | `--json` (always JSON) | Yes + connected | `GET /api/project/{id}/ml/anomalies/` | Always JSON | `VERIFIED_TESTS` |
| `noir anomaly action` | `ml_commands.go:309-334` | `acknowledge` / `resolve` / `dismiss` anomaly event | `<event-id>`, `--action`, `--json` | Yes + connected | `POST /api/project/{id}/ml/anomalies/{id}/action/` | Yes | `VERIFIED_TESTS` |
| `noir fault` (`list\\|containers\\|inject\\|listen`) | `fault.go:48-762` | Real Docker `tc netem` / `stress-ng` / `stop` / `restart` + HTTP probe + rollback + daemon | `inject <type> -t -d -l -j --loss -w -m --timeout -p -y`, `listen -i -c` | `listen` requires auth+project; `inject` ignores 400 when daemon offline | `/api/projects/{id}/faults/...` | No | `VERIFIED_TESTS` (scoring unit tests pass; `fault.go` untested) |
| `noir analyze` | `analyze.go:22-154` | Static Lynx architecture & reliability scan + optional log/profile sync | `-p/--path` | Optional | `POST /profile/`, `/stream-logs/` | No | `VERIFIED_TESTS` (`lynx` unit tests) |
| `noir scan` | `scan.go:21-106` | Lynx tech scan + Docker container discovery | `-p/--path` | Optional | `POST /profile/` | No | `VERIFIED_TESTS` (`lynx`/`detector` tests) |
| `noir run` | `run.go:21-280` | Builds container, runs tests inside container, streams logs; **BUG: omits `'status'`** | `-i/--image`, `-p/--port`, `-c/--cmd` | Yes + connected + Docker | `POST /stream-logs/`, `/test-runs/` | No | `STATIC_VERIFIED` |

*Other non-AI utility commands discovered in `cli/cmd/root.go`: `noir login` (`github`, `google`), `noir logout`, `noir whoami`, `noir connect` (`init`), `noir disconnect`, `noir status`, `noir config` (`get`, `set`), `noir doctor`.*

---

## Section 10 — Backend API Inventory

All project-scoped routes are mounted under both `/api/project/<str:identifier>/` and `/api/projects/<str:identifier>/` (`backend/backend/urls.py:46-47`) and enforce `IsAuthenticated` + `get_project_with_permission()` unless noted.

| HTTP Method | Endpoint | Handler (`file:class`) | Authentication / RBAC | Implementation Status | Verification |
|---|---|---|---|---|---|
| `GET` | `/api/project/<id>/intelligence/status/` | `intelligence/views.py:IntelligenceEngineStatusView` | `IsAuthenticated` + project RBAC | `PRESENT` (reports `model_available: False`) | `VERIFIED_TESTS` |
| `GET` | `/api/project/<id>/intelligence/decisions/` | `intelligence/views.py:IntelligenceDecisionListView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET, POST, PATCH` | `/api/project/<id>/faults/<fid>/test-drafts/` | `projects/regression_drafts.py:TestDraftView` | `IsAuthenticated` + project RBAC | `PRESENT` (6 fault templates; no reject/delete) | `VERIFIED_TESTS` |
| `GET, POST` | `/api/project/<id>/faults/<fid>/test-drafts/<idx>/pilot/` | `projects/regression_execution.py:RegressionPilotView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/faults/<fid>/test-drafts/<idx>/pilot/review/` & `.../decide/` | `projects/loop_review.py:LoopReview` | `IsAuthenticated` + project RBAC + `run__executor=user` | `PRESENT` (Phase 7 deterministic only) | `VERIFIED_TESTS` |
| `GET, POST` | `/api/project/<id>/requirements/` | `projects/requirements.py:RequirementList` | `IsAuthenticated` + project RBAC | `PRESENT` (5 deterministic NL templates) | `VERIFIED_TESTS` |
| `GET, PATCH` | `/api/project/<id>/requirements/<rid>/` | `projects/requirements.py:RequirementDetail` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET, POST, PATCH` | `/api/project/<id>/requirements/<rid>/test-drafts/` | `projects/requirements.py:RequirementDrafts` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET, POST` | `/api/project/<id>/requirements/<rid>/test-drafts/<idx>/pilot/` | `projects/regression_execution.py:RegressionPilotView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/requirements/<rid>/test-drafts/<idx>/pilot/review/` & `.../decide/` | `projects/loop_review.py:LoopReview` | `IsAuthenticated` + project RBAC + `run__executor=user` | `PRESENT` (Phase 7 deterministic only) | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/case-history/junit/` | `projects/case_history.py:JUnitImport` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET, POST` | `/api/project/<id>/case-history/candidates/` | `projects/case_history.py:FlakyCandidates` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET` | `/api/project/<id>/case-history/failure-groups/` | `projects/case_history.py:FailureGroups` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET` | `/api/project/<id>/case-history/runs/<run_id>/` | `projects/case_history.py:CaseRunDetail` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET, POST` | `/api/project/<id>/test-selection/` | `projects/pr_selection.py:PullRequestTestSelectionView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/experiment-recommendations/` | `projects/experiment_recommendations.py:ExperimentRecommendationsView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET` | `/api/project/<id>/faults/<fid>/report/` | `projects/views.py:ProjectFaultReportAPIView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET` | `/api/project/<id>/chaos/collective-report/` | `projects/views.py:ProjectChaosCollectiveReportAPIView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET, POST` | `/api/project/<id>/campaigns/` | `campaigns/views.py:CampaignListCreateView` | `IsAuthenticated` + project RBAC | `PARTIAL` (omits `execution_mode`/`adaptive_policy`/`pinned_model`) | `VERIFIED_TESTS` |
| `GET` | `/api/project/<id>/campaigns/approved-tests/` | `campaigns/views.py:CampaignApprovedTestsView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/campaigns/reconcile/` | `campaigns/views.py:CampaignReconcileView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET, POST` | `/api/project/<id>/campaigns/runners/heartbeat/` | `campaigns/views.py:CampaignRunnerHeartbeatView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET` | `/api/project/<id>/campaigns/<cid>/` | `campaigns/views.py:CampaignDetailView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/campaigns/<cid>/validate\\|start\\|pause\\|resume\\|cancel\\|emergency-stop/` | `campaigns/views.py:Campaign*View` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET` | `/api/project/<id>/campaigns/<cid>/attempts\\|events\\|report/` | `campaigns/views.py:Campaign*View` | `IsAuthenticated` + project RBAC | `PRESENT` (`report` hardcodes `ml_model_available=False`) | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/campaigns/<cid>/dispatch/` | `campaigns/views.py:CampaignDispatchView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/campaigns/<cid>/attempts/<uid>/ack\\|result/` | `campaigns/views.py:CampaignAttempt*View` | `IsAuthenticated` + project RBAC | `PRESENT` (`result` drops `attempt_number`/`timeout`/`throughput` features) | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/campaigns/<cid>/cleanup/verify/` | `campaigns/views.py:CampaignCleanupVerifyView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/telemetry/ingest/` | `telemetry/views.py:TelemetryIngestView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET` | `/api/project/<id>/telemetry/runs/<rid>/` & `campaigns/<cid>/` | `telemetry/views.py:RunTelemetryDetailView`, `CampaignTelemetryView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET` | `/api/project/<id>/telemetry/windows\\|logs\\|quality\\|features/<rid>/` | `telemetry/views.py:*` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET, POST` | `/api/project/<id>/telemetry/baselines/` | `telemetry/views.py:TelemetryBaselineView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/telemetry/datasets/export/` | `telemetry/views.py:TelemetryDatasetExportView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET` | `/api/project/<id>/lab/scenarios/` | `lab/views.py:LabScenariosView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/lab/breakpoint/` | `lab/views.py:LabBreakpointView` | `IsAuthenticated` + project RBAC | `PRESENT` (in-process Lab fixture only) | `VERIFIED_TESTS` |
| `GET, POST` | `/api/project/<id>/lab/campaigns/` | `lab/views.py:LabCampaignRunView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET, POST` | `/api/project/<id>/lab/datasets/` | `lab/views.py:LabDatasetsView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/lab/datasets/<did>/validate/` | `lab/views.py:LabDatasetValidateView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET` | `/api/project/<id>/lab/datasets/<did>/export/` | `lab/views.py:LabDatasetExportView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET` | `/api/project/<id>/ml/models/` & `models/<mid>/` | `ml_models/views.py:ModelListView`, `ModelDetailView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/ml/models/train/` | `ml_models/views.py:ModelTrainView` | `IsAuthenticated` + project RBAC | `PRESENT` (`LabDatasetVersion` only) | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/ml/models/<mid>/transition\\|monitor/` | `ml_models/views.py:ModelTransitionView`, `ModelMonitoringView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/ml/models/compare\\|rollback\\|predict/` | `ml_models/views.py:ModelCompareView`, `ModelRollbackView`, `ModelPredictView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET, POST` | `/api/project/<id>/ml/policies/` | `ml_models/views.py:AdaptivePoliciesView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/ml/policies/simulate\\|evaluate/` | `ml_models/views.py:AdaptiveSimulateView`, `AdaptiveEvaluateView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `GET, POST` | `/api/project/<id>/ml/anomalies/` | `ml_models/views.py:AnomalyListAssessView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `POST` | `/api/project/<id>/ml/anomalies/<eid>/action/` | `ml_models/views.py:AnomalyEventActionView` | `IsAuthenticated` + project RBAC | `PRESENT` | `VERIFIED_TESTS` |
| `WS` | `/ws/project/<code >/logs/?token=<jwt>` | `projects/consumers.py:ProjectLogsConsumer` | JWT / session + project RBAC (`4003` reject) | `PRESENT` | `VERIFIED_TESTS` |

---

## Section 11 — Frontend Inventory

### Routes & Pages (`frontend/src/App.tsx`, `frontend/src/pages/`)
- **Intelligence Host Pages:**
  - `/dashboard/projects/:projectId/analytics` & `/company/projects/:projectId/analytics` (`ProjectAnalyticsPage.tsx`): mounts `IntelligenceStatusPanel`, `NoirLabWorkspace`, `ModelRegistryWorkspace`, `AnomalyWorkspace`, `TelemetryWorkspace`, `CaseHistory`, `PullRequestTests`, `TestHistoryAnalytics`. *(Has synthetic fallback project object at `L65-74` on non-OK project fetch.)*
  - `/dashboard/projects/:projectId` (`ProjectDetail.tsx`) & `/company/projects/:projectId` (`CompanyProjectDetail.tsx`): mounts `RequirementsWorkspace`, `CampaignWorkspace`, `FaultInjectionPanel`, `LiveStreamTerminal`. *(Both contain synthetic fallback project constructs on error; `CompanyProjectDetail` `L136-172` omits `setError` so fake data appears real; `ProjectDetail` `L148` sets error.)*
  - `/admin/projects/:projectId` (`AdminProjectDetailPage.tsx`): mounts `CaseHistory` and `RequirementsWorkspace` cleanly without mocks.
  - `/.../chaos/reports/:experimentId` (`ChaosExperimentReportPage.tsx`): mounts `RegressionDraftReview` (`L1643`); contains `8.15`/`8.0` numeric fallbacks at `L573-577, 621, 1019` when baseline latency is null.
  - `/.../reports` (`ProjectReportsPage.tsx`): contains `8.15` fallback at `L968` and prefers experiment IDs `70`/`68` (`L626-627`).
  - `/.../chaos/reports` (`ChaosCollectiveReportPage.tsx`): clean API normalization, no mocks.
- **Admin Pages with Mock Fallbacks (Non-Intelligence Security/Quality Finding):**
  - `AdminDashboard.tsx` (`L30-47, 110-137`): silently displays hardcoded `DEMO_USERS`, `DEMO_COMPANIES`, `DEMO_PROJECTS` when admin API fails.
  - `AdminManageUsers.tsx` (`L10-53, 116-129`): silently displays `fallbackUsers` (including hardcoded personal username/email) on API failure; `L324` calls nonexistent `POST /api/user/`.

### Intelligence Components (`frontend/src/components/`)

| Component | API Connections | Uses Mock Data? | Loading / Empty / Error States | Confirmed Defects |
|---|---|---|---|---|
| `AnomalyWorkspace.tsx` | `GET /ml/anomalies/`, `POST /ml/anomalies/:id/action/` | No | Spinner & empty state; **no error state** | **BROKEN POST:** omits `'Content-Type': 'application/json'` (`L43-46`) -> DRF HTTP `415`; omits `checkAndRefreshToken()` |
| `CampaignBanner.tsx` | None (marketing banner) | Static marketing copy | N/A | None (decorative) |
| `CampaignWorkspace.tsx` | `/campaigns/...` + WebSocket | No | Complete loading/empty/error states | Cannot select `execution_mode` or `adaptive_policy`; omits `checkAndRefreshToken()` |
| `CaseHistory.tsx` | `/case-history/...` | No | Complete loading/empty/error + pagination | Omits `checkAndRefreshToken()` |
| `FaultDetailModal.tsx` | Presentational (`FaultRecord` prop) | No | Handles null/empty tabs | None |
| `FaultInjectionPanel.tsx` | `/faults/...`, `/containers/`, `/stream-status/`, `/experiment-recommendations/`, WS | No | Loading/empty/form error | `fetchFaults` error logged to console only; omits `checkAndRefreshToken()` |
| `FaultReportModal.tsx` | Presentational | No | Handles empty fields | None |
| `IntelligenceStatusPanel.tsx` | `GET /intelligence/status/` | No | Empty & error states; **no initial loading state** | Omits `checkAndRefreshToken()` |
| `LiveStreamTerminal.tsx` | `GET /stream-status/`, WS `/ws/project/:code/logs/` | No | Idle/connected states | None |
| `ModelRegistryWorkspace.tsx` | `GET/POST /ml/models/...`, `/ml/policies/...` | No | Empty/notice/error; **no initial loading state** | **BROKEN POSTs (`L80,104,127`):** omit `'Content-Type': 'application/json'` -> DRF HTTP `415`; missing monitor/compare/rollback UI |
| `NoirLabWorkspace.tsx` | `GET /lab/scenarios/`, `GET/POST /lab/datasets/`, `POST /lab/campaigns/` | No | Loading/empty/error | **BROKEN POSTs (`L82,105`):** omit `'Content-Type': 'application/json'` -> DRF HTTP `415`; missing `breakpoint`, `development`/`extended` profiles, `validate`, `export` |
| `PullRequestTests.tsx` | `GET /test-selection/`, `GET /case-history/candidates/` | No | Loading/empty/error + Retry | Child `Recommendation` fetch (`L55-56`) lacks `.ok`/`.catch()`; omits `checkAndRefreshToken()` |
| `RegressionDraftReview.tsx` | `GET/POST/PATCH .../test-drafts/` | No | Loading/error/`409` reload | Omits `checkAndRefreshToken()` |
| `RegressionPilot.tsx` | `GET/POST .../pilot/` | No | Client JSON validation/error/empty | Omits `checkAndRefreshToken()` |
| `RequirementsWorkspace.tsx` | `GET/POST/PATCH /requirements/...` | No | Complete loading/clarification/error | Omits `checkAndRefreshToken()` |
| `TelemetryWorkspace.tsx` | `GET/POST /telemetry/...` | No | Loading/empty/error + `'Unavailable'` format | Omits `checkAndRefreshToken()` |
| `TestHistoryAnalytics.tsx` | Presentational (`testRuns` prop) | No | Skeleton & empty states | Shows `lab-local` runs mixed with real project `TestRun`s |

---

## Section 12 — Dataset and Model Artifact Inventory

### Discovered Datasets & Schemas (Source Code + `backend/dev.sqlite3`)
- **Dataset Schemas (`feature_schema_version='1.0.0'`, `label_schema_version='1.0.0'`):**
  - 19 numeric features + 2 categorical features (`fault_type`, `workload_profile`) in `ml_models/predict_pipeline.py:26-51`; 6 numeric features (`ANOMALY_FEATURE_KEYS`) in `ml_models/detect_pipeline.py:22-29`.
  - Labels: `execution_outcome`, `assertion_passed`, `next_attempt_failure` (with `label_censored`), `anomaly_label` (`normal`/`abnormal`), `failure_class`, `recovery_label`.
- **Training & Dataset Builders:**
  - `backend/apps/lab/dataset_builder.py` (`LabDatasetBuilder`, `LabDatasetVersion`)
  - `backend/apps/telemetry/dataset_export.py` (`TelemetryDatasetExporter`, `TelemetryDatasetExport` — 0 rows in `dev.sqlite3`)
  - `backend/apps/ml_models/predict_pipeline.py` (`NoirPredictTrainer`) & `detect_pipeline.py` (`NoirDetectTrainer`)
- **Stored `LabDatasetVersion` Records in `backend/dev.sqlite3`:**
  1. `id=1` `dormcare-lab-ds:v1` — `8` records, `2` variants (`healthy_v1`, `defective_no_fallback`), `2` scenarios (`cache_unavailable`, `network_dependency_delay`), splits `train=6, val=0, cal=2, test=0, unseen=0`.
  2. `id=2` `dormcare-lab-ds-v2:v1` — `121` records (`84` uncensored), `6` variants, `7` scenarios, splits `train=64, val=24, cal=8, test=8, unseen=17` (note: only `4` uncensored test samples, `0` positives).
  3. `id=3` `dormcare-lab-ds-v3:v1` — `221` records (`159` uncensored), `6` variants, `7` scenarios, splits `train=100, val=30, cal=28, test=28, unseen=35`.

### Stored Model Artifacts in `backend/dev.sqlite3` (`ml_models_registeredmodel`, pure JSON + SHA-256; 0 `.pkl`/`.joblib`/`.onnx` files on disk)

| ID | Capability | Name : Version | Algorithm | Dataset | Lifecycle State | `is_champion` | Key Stored Metrics |
|---:|---|---|---|---|---|---:|---|
| 1 | `Noir-Predict` | `dormcare-predict:v1` | `logistic_regression` | DS 2 (`121` recs) | `VALIDATION_FAILED` | `0` | Test (`n=4, pos=0`): `brier=0.25`, `uncal_brier=0.619396`, `rule_based_brier=0.01165` |
| 2 | `Noir-Predict` | `dormcare-predict:v2` | `logistic_regression` | DS 2 (`121` recs) | `VALIDATION_FAILED` | `0` | Identical SHA-256 (`99fe6ea1...`) & metrics to `v1` |
| 3 | `Noir-Detect` | `dormcare-detect:v1` | `isolation_forest` | DS 2 (`121` recs) | `DEPRECATED` | `0` | `threshold=0.576502`, `fpr=0.25`, `detection_recall=1.0` |
| 4 | `Noir-Detect` | `dormcare-detect:v2` | `isolation_forest` | DS 2 (`121` recs) | `QUARANTINED` | `0` | `threshold=0.576502`, `fpr=0.25`, `detection_recall=1.0` |
| 5 | `Noir-Detect` | `dormcare-detect:v3` | `isolation_forest` | DS 3 (`221` recs) | `QUARANTINED` | `0` | `threshold=0.537207`, `fpr=0.125`, `detection_recall=0.0` (pre-zero-variance fix) |
| **6** | `Noir-Predict` | `dormcare-predict:v3` | `logistic_regression` | DS 3 (`221` recs) | **`ACTIVE`** | **`1`** | Test (`n=21, pos=12`): `brier=0.000412`, `roc_auc=1.0`, `ece=0.009168`, `unseen_brier=0.001056` *(Drift Report #4 shows `max_psi=7.877285`, `drift_detected=True`, `alert_level=critical`, still `ACTIVE`)* |
| 7 | `Noir-Detect` | `dormcare-detect:v4` | `isolation_forest` | DS 1 (`8` recs) | `DEPRECATED` | `0` | `threshold=0.52608`, `fpr=0.1667`, `detection_recall=1.0` |
| **8** | `Noir-Detect` | `dormcare-detect:v5` | `isolation_forest` | DS 3 (`221` recs) | **`ACTIVE`** | **`1`** | `threshold=0.481474`, `fpr=0.125`, `detection_recall=0.8` |

---

## Section 13 — Historical Claims Verification (Stage 5)

| Historical Claim | Classification | Current Evidence & Comparison |
|---|---|---|
| Noir-Predict training and failed validation | **Supported by stored evidence** & **Different in the current implementation** | `dev.sqlite3` `RegisteredModel #1 & #2` (`dormcare-predict v1/v2` on DS2) failed validation (`VALIDATION_FAILED`). Later `RegisteredModel #6` (`v3` on DS3) passed validation and is now `ACTIVE` champion (`brier=0.000412`). |
| Noir-Predict Brier score of `0.25000` | **Supported by stored evidence** & **Different in the current implementation** | Exact match on historical `RegisteredModel #1 & #2` (`test_metrics.brier_score = 0.25` due to collapsed Platt `coef=0.0` on 4 all-negative test rows). Current `ACTIVE` champion `#6` has `brier_score = 0.000412`; unit test (`ml_models/tests.py`) achieves `0.000388`. |
| Rule-based Brier score of `0.01165` | **Supported by stored evidence** & **Different in the current implementation** | Exact match in `RegisteredModel #1 & #2` `baseline_metrics.rule_based.brier_score = 0.01165` on DS2 (`n=4`). On DS3 (`RegisteredModel #6`), `rule_based.brier_score = 0.031522`. |
| Four uncensored test observations | **Supported by stored evidence** & **Different in the current implementation** | Exact match in `RegisteredModel #1 & #2` (`test_samples=4`, `test_metrics.sample_count=4` out of 8 test records in DS2). Current DS3 has `21` uncensored test observations (`#6`). |
| Zero positive test observations | **Supported by stored evidence** & **Different in the current implementation** | Exact match in `RegisteredModel #1 & #2` (`test_metrics.positive_count = 0`). Current DS3 (`#6`) has `12` positive test observations (`prevalence=0.5714`). |
| Noir-Detect model ID `3` | **Supported by stored evidence** & **Historical only** | `RegisteredModel #3` (`dormcare-detect:v1`) exists in `dev.sqlite3`, now `DEPRECATED` (`is_champion=0`). Current champion is Model ID `8` (`dormcare-detect:v5`). |
| Noir-Detect recall of `100%` | **Supported by stored evidence** & **Different in the current implementation** | `RegisteredModel #3` (`v1`), `#4` (`v2`), and `#7` (`v4`) had `detection_recall = 1.0` (`100%`, and unit test achieves `1.0`). Current `ACTIVE` champion `#8` (`v5` on DS3) has `detection_recall = 0.8` (`80%`). |
| Noir-Detect false positive rate of `25%` | **Supported by stored evidence** & **Different in the current implementation** | `RegisteredModel #3` (`v1`) and `#4` (`v2`) had `false_positive_rate = 0.25` (`25%`). Current `ACTIVE` champion `#8` (`v5`) has `0.125` (`12.5%`); unit test achieves `0.0476` (`4.76%`). |
| Noir-Detect champion deployment | **Reproduced** & **Supported by stored evidence** | `RegisteredModel #8` (`dormcare-detect:v5`) is currently deployed as `ACTIVE` champion (`is_champion=1`) in `dev.sqlite3`, and `ml_models/tests.py` verifies champion deployment. |
| Model monitoring with `drift_detected: false` | **Supported by stored evidence** & **Different in the current implementation** | `ModelDriftReport #1` (for Model #3), `#2`, and `#3` had `drift_detected=0` (`false`) solely because **`sample_count=0`**. Report `#4` (for active champion Model #6, `sample_count=16`) recorded **`drift_detected=1` (`true`), `max_psi=7.877285`, `alert_level='critical'`**! |
| Adaptive execution savings of `37.19%` | **Supported by stored evidence** & **Different in the current implementation** | `AdaptiveSimulationResult #1` (on DS2, `STATISTICAL_ADAPTIVE`) saved `45/121` attempts = `37.19%`. Result `#2` (on DS3, `ML_ADAPTIVE`) saved `90/221` = `40.72%`. Current unit test (`ml_models/tests.py`) achieves `48.75%`. |
| Zero missed failures during policy simulation | **Reproduced** & **Supported by stored evidence** | Both stored simulations (`#1` and `#2`) and current unit test (`ml_models/tests.py`) show `failures_missed = 0` (`missed_failure_rate = 0.0`). |
| A dataset containing `121` records | **Supported by stored evidence** & **Different in the current implementation** | `LabDatasetVersion #2` (`dormcare-lab-ds-v2`) has `121` records (`dev.sqlite3`). Newer `LabDatasetVersion #3` has `221` records; built-in profiles generate `8` (`smoke`), `100` (`development`), or `210` (`extended`). |
| Six Lab application variants | **Reproduced** | Exact match in `noir-lab/applications/shop_service.py:17-48` (`VARIANT_DEFINITIONS` has 6 variants). |
| Seven Lab scenarios | **Reproduced** | Exact match in `noir-lab/scenarios/library.py:5-107` (`SCENARIOS` has 7 scenarios). |
| A previous verification reporting `75` passing tests | **Contradicted by current evidence** | Current verified test counts are **164** passing Django backend tests (`manage.py test apps`) + **25** passing Go CLI unit tests (`make -C cli test`) = **189** passing automated tests (`README.md:7` cites `255` including missing/stale Selenium/pytest counts). |
| Breakpoint boundary between `130 ms` and `140 ms` injected network delay | **Reproduced** | Directly verified by running `python3 noir-lab/breakpoint_campaign.py` (exit 0) and `lab/tests.py`: `highest_passing_delay_ms=130` (`59.5 ms`), `lowest_failing_delay_ms=140` (`62.0 ms`), CPU-only `27.0 ms`, delay-only `37.0 ms`, `requires_combination_in_trials=True`. |

---

## Section 14 — External AI Dependency Report

- **External AI Providers Used:** **None.** Zero calls to OpenAI, Anthropic, Google Gemini, Groq, Cohere, HuggingFace Inference API, or Ollama exist anywhere in `backend/`, `cli/`, `frontend/src/`, or `noir-lab/`.
- **Dependency Hygiene Finding:** `frontend/package-lock.json` and `frontend/bun.lock` still contain a stale `@google/genai` lockfile entry, but `@google/genai` is absent from `frontend/package.json` and has zero imports in `frontend/src/`. `cli/internal/config/config.go:120` reads `API_KEY` only as a legacy env alias for `NOIR_API_URL` (the Noir backend URL).
- **Files Referencing Provider Env Vars:** Only automated test files (`backend/apps/intelligence/tests.py:223`, `projects/test_requirements.py:16`, `projects/test_ai_recommendations.py:16,35`, `projects/test_case_history.py:22`, `projects/test_regression_drafts.py:29`) explicitly clear `OPENAI_API_KEY` / `GEMINI_API_KEY` / `GROQ_API_KEY` / `OLLAMA_HOST` and mock `requests` to prove zero external AI calls occur.
- **Locally Powered & Offline Capabilities:** Regression drafting templates, requirement template analysis, chaos reporting, flaky test triage, PR test selection, `Noir-Predict`, `Noir-Detect`, `AdaptiveDecisionArbiter`, drift monitoring, Noir Lab simulations, and `breakpoint_campaign.py` all execute 100% locally and offline.
- **Non-AI Network Dependencies (for full offline verification):**
  1. Go CLI defaults to `https://api.amalskumar.dev` unless `--local` or `NOIR_API_URL` is configured.
  2. `cli/internal/docker/manager.go:395-430` falls back to pulling `gaiadocker/iproute2` or `alpine` (`apk add iproute2`) if the target container lacks `tc`.
  3. GitHub/Google OAuth login (`accounts/services/github.py`, `google.py`) requires internet access (password login works offline).
- **What Remains to Be Independent Without Losing Capability:** Noir is already genuinely independent of external AI providers. Its trade-off is that arbitrary natural-language requirements (`A19`) and non-template faults (`A01`) return `400` requesting structured human input, and `Noir-Diagnose` / `Noir-Plan` ML models are not yet built.

---

## Section 15 — Missing and Incomplete Features

### Category A — Generative AI and regression test generation

- **A01** (`PARTIAL` / `L3`): AI-powered regression test generation from failed fault experiments — **Gap:** Uses 6 fixed templates (`container_stop`, `container_restart`, `network_delay`, `network_loss`, `cpu_stress`, `memory_stress`); unsupported fault types return HTTP `400 unsupported_fault_template`; no generative AI model is used. **Missing:** Generative or generalized synthesis for arbitrary fault types and direct multi-step test body synthesis.
- **A03** (`PARTIAL` / `L3`): Automatic extraction of experiment hypotheses, expected behavior and actual behavior — **Gap:** Cannot infer expected behavior from application source code or specs when absent in fault metadata. **Missing:** Automatic extraction of expected SLOs from project profile or OpenAPI/code specs.
- **A04** (`PARTIAL` / `L3`): Evidence-grounded generation using experiment logs and observations — **Gap:** Does not inspect raw stdout/stderr log lines or raw HTTP probe timestamps from `FaultInjectionLog`. **Missing:** Structured log-line and probe-window extraction into draft evidence.
- **A11** (`NOT_PRESENT` / `L0`): Regression draft rejection and regeneration — **Gap:** Users cannot reject a bad draft or force regeneration after editing fault expectations. **Missing:** Draft `status` (`DRAFT`/`REJECTED`), `DELETE` or `POST .../regenerate/` endpoint, and UI reject button.
- **A12** (`PARTIAL` / `L2`): Regression draft versioning and revision history — **Gap:** Prior unapproved edits are overwritten in `RegressionTestDraft` without a revision history table. **Missing:** `RegressionTestDraftRevision` history table or audit log of draft edits.
- **A13** (`PARTIAL` / `L3`): Conversion of approved drafts into executable test code — **Gap:** Requires the target repository's `conftest.py` to already implement the fixture executing the actual fault/scenario setup and returning a dict observation. **Missing:** Automated fixture scaffolding or multi-step HTTP/CLI assertion rendering.
- **A17** (`NOT_PRESENT` / `L0`): Automatic verification of generated regression tests — **Gap:** No automated pre-merge dry-run or fail-to-pass verification of newly approved regression tests. **Missing:** Background verification job or CLI auto-verify hook on approval.
- **A19** (`PARTIAL` / `L3`): Regression test generation from natural-language acceptance criteria — **Gap:** Cannot understand arbitrary domain requirements outside the 5 hardcoded keyword patterns without human manual structuring. **Missing:** Local NLP/SLM parser or broader deterministic grammar for arbitrary requirements.
- **A20** (`PARTIAL` / `L3`): Regression test lifecycle management — **Gap:** No soft-delete, deprecation, or supersession flags on `ApprovedRegressionTest` or `RegressionTestDraft`. **Missing:** Lifecycle states (`DRAFT`, `APPROVED`, `DEPRECATED`, `ARCHIVED`, `REJECTED`) and cleanup endpoints.
- **A21** (`PARTIAL` / `L2`): Safe execution and sandboxing of generated code — **Gap:** Fixtures in the target repository's `conftest.py` execute unsandboxed with the runner user's full host privileges and network access. **Missing:** Containerized/sandboxed pytest runner (e.g., ephemeral Docker container with `--network=none` or restricted capabilities).

### Category B — AI analysis, diagnosis and reporting

- **B01** (`PARTIAL` / `L3`): AI-powered analysis of fault experiment results — **Gap:** Purely deterministic rules; does not invoke `Noir-Predict`, `Noir-Detect`, or any learned diagnostic model. **Missing:** ML-assisted anomaly/diagnostic enrichment on `FaultInjection` reports.
- **B02** (`PARTIAL` / `L3`): AI analysis of failed regression runs — **Gap:** Does not analyze pytest tracebacks or connect to `NoirPredictPredictor` / `AnomalyDetector`. **Missing:** Integration of `ml_models` predictors and traceback/telemetry analysis into `LoopReview`.
- **B03** (`PARTIAL` / `L2`): Automated analysis of execution logs — **Gap:** No log anomaly detection, stack-trace clustering, or regex/ML log parser for `FaultInjectionLog`. **Missing:** Automated log parser/classifier over `FaultInjectionLog` and `StructuredLogEvent`.
- **B11** (`PARTIAL` / `L2`): AI review history in the CLI — **Gap:** No `noir intelligence decisions` or `noir regression history` CLI command exists. **Missing:** Dedicated CLI subcommand calling `GET /api/project/<id>/intelligence/decisions/`.
- **B15** (`PARTIAL` / `L2`): AI-assisted flaky-test triage — **Gap:** No ML clustering, log correlation, or root-cause classification of why the test flaked. **Missing:** Correlation of flaky candidates with resource/latency telemetry or `Noir-Diagnose`.
- **B16** (`PARTIAL` / `L3`): Distinction between infrastructure failures and application failures — **Gap:** `intelligence/reporting.py:76` explicitly states evidence is insufficient to isolate application code vs environment state when an assertion fails. **Missing:** Automated environment-vs-code fault localization (`Noir-Diagnose`).
- **B17** (`PARTIAL` / `L3`): Failure categorization — **Gap:** No ML classifier (`Noir-Diagnose`) predicts failure categories from runtime logs/telemetry. **Missing:** Supervised multi-class failure classifier (`Noir-Diagnose`).
- **B18** (`PARTIAL` / `L2`): Automated root-cause investigation — **Gap:** Does not dispatch diagnostic follow-up experiments or isolate multi-service root causes automatically. **Missing:** Autonomous investigation loop (`RUN_DIAGNOSTIC_TEST`) and `Noir-Diagnose`.
- **B19** (`PARTIAL` / `L3`): Correlation between telemetry, fault configuration and failure — **Gap:** `DeterministicExecutionController` does not load `ExecutionTelemetrySummary` for `TestRun`. **Missing:** Wire `ExecutionTelemetrySummary` into `DeterministicExecutionController._build_observation`.

### Category C — AI execution loop

- **C01** (`PARTIAL` / `L3`): AI-assisted regression execution loop — **Gap:** Phase 7 `--ai-loop` is NOT connected to ML (`model_available=False`), and `CampaignCreateSerializer` omits `execution_mode`/`adaptive_policy`/`pinned_model` so ML campaigns cannot be configured via REST API or CLI. **Missing:** Unify `DeterministicExecutionController` with `AdaptiveDecisionArbiter`, and expose `adaptive_policy` in `CampaignCreateSerializer`.
- **C04** (`PARTIAL` / `L3`): Minimum observation requirements — **Gap:** Not enforced in `noir regression --ai-loop` (Phase 7 fixed budget). **Missing:** Minimum-observation enforcement for `noir regression` when adaptive mode is enabled.
- **C08** (`PARTIAL` / `L3`): Continue testing when failure risk is elevated — **Gap:** Not active in `noir regression --ai-loop` (`LoopReview`) and cannot be attached to new campaigns via `CampaignCreateSerializer`. **Missing:** API/CLI wiring to attach `AdaptivePolicy` on campaign creation and `LoopReview` integration.
- **C10** (`PARTIAL` / `L3`): Stop testing when risk is sufficiently low — **Gap:** Disconnected from `noir regression --ai-loop` (`LoopReview`) and `CampaignCreateSerializer` omits `adaptive_policy`/`execution_mode`. **Missing:** API/CLI wiring to enable `STATISTICAL_ADAPTIVE` or `ML_ADAPTIVE` policies on user-created campaigns and `noir regression`.
- **C14** (`PARTIAL` / `L3`): ML-assisted execution decisions — **Gap:** Cannot be selected by normal users via `POST /campaigns/` or `noir campaign create --mode` because `CampaignCreateSerializer` discards `execution_mode` and omits `adaptive_policy`. **Missing:** Add `execution_mode`, `adaptive_policy_id`, and `pinned_model_id` to `CampaignCreateSerializer` and UI.
- **C16** (`PARTIAL` / `L3`): Human-configurable execution policy — **Gap:** No frontend UI or CLI command to create/edit/attach `AdaptivePolicy` to a campaign. **Missing:** `PATCH /ml/policies/<id>/`, CLI `noir policy create/update`, and frontend policy config UI.
- **C20** (`PARTIAL` / `L3`): Visualization of repeated execution results — **Gap:** No interactive visualization of `p_immediate_failure` / `p_remaining_budget_failure` across repeated attempts of a series. **Missing:** Risk-trajectory chart over attempt numbers `1..N`.

### Category D — Noir-Predict: Failure probability prediction

- **D06** (`NOT_PRESENT` / `L0`): Retry history features — **Gap:** Cannot distinguish flaky failures rescued by infra retries vs clean attempts. **Missing:** Extract `prior_infra_retries` and `current_retry_count` into `TemporalFeatureExtractor` and `NUMERIC_FEATURES`.
- **D08** (`PARTIAL` / `L3`): Environment and telemetry features — **Gap:** `environment` is not encoded into features, and `cpu_utilization_variation` is frequently missing (`None`, imputed) when runner/target CPU is unavailable. **Missing:** Optional environment categorical feature and real target CPU/memory collectors.
- **D09** (`NOT_PRESENT` / `L0`): Commit or application version features — **Gap:** Model cannot condition failure probability on whether the application version/commit changed since the previous run. **Missing:** Commit-change indicator (`same_commit_as_prior`), changed-files count, and app version change features.
- **D15** (`PARTIAL` / `L3`): Integration with the adaptive execution loop — **Gap:** `CampaignCreateSerializer` omits `adaptive_policy`/`pinned_model`/`execution_mode`, preventing API/CLI users from creating ML-adaptive campaigns; `LoopReview` remains Phase-7 unavailable. **Missing:** Wire `adaptive_policy` into `CampaignCreateSerializer` and `DeterministicExecutionController`.
- **D16** (`PARTIAL` / `L3`): Prediction confidence or uncertainty — **Gap:** Point probabilities can be overconfident on out-of-distribution inputs without explicit epistemic confidence intervals. **Missing:** Per-prediction uncertainty/confidence intervals (e.g., Laplace/bootstrap covariance or OOD distance gating).
- **D21** (`NOT_PRESENT` / `L0`): Handling of class imbalance — **Gap:** No class-imbalance strategy or configurable `class_weight` option. **Missing:** Configurable `class_weight` (with prior-odds recalibration) or focal/stratified handling for imbalanced real suites.
- **D25** (`PARTIAL` / `L3`): Model validation and promotion gates — **Gap:** Weak initial Brier threshold (`+ 0.02` slack over constant prevalence, ignoring `rule_based`, `roc_auc`, and sample count). **Missing:** Stricter validation gate (require `roc_auc >= 0.7`, beat `rule_based` or `constant_prevalence` strictly, min test positives).

### Category E — Noir-Detect: Anomaly detection

- **E03** (`PARTIAL` / `L3`): Detection of abnormal execution duration — **Gap:** Total test-suite execution duration (`duration_ms` / `avg_execution_duration_ms`) is omitted from `ANOMALY_FEATURE_KEYS`. **Missing:** Add `execution_duration_ms` to `ANOMALY_FEATURE_KEYS` or real-run anomaly detector.
- **E05** (`PARTIAL` / `L2`): Detection of abnormal dependency behavior — **Gap:** No dependency-specific feature vectorization (`db_metrics` / `dependency_metrics`) in `AnomalyDetector`. **Missing:** Extract `db_metrics` and `dependency_metrics` fields into `AnomalyDetector`.
- **E06** (`PARTIAL` / `L3`): Detection of abnormal resource utilization — **Gap:** CPU utilization is not monitored by `AnomalyDetector` (and Go CLI `target_cpu_percent` is `UNAVAILABLE`). **Missing:** Real target container CPU/memory stats collection (`docker stats`) and CPU features in `AnomalyDetector`.
- **E10** (`PARTIAL` / `L3`): Configurable anomaly thresholds — **Gap:** Operators cannot tune anomaly sensitivity thresholds per project or environment without code changes. **Missing:** Project-level `AnomalyPolicy` / threshold settings and CLI `--contamination` flag.
- **E12** (`PARTIAL` / `L3`): Model evaluation — **Gap:** No independent `test` split evaluation for `Noir-Detect` (`test_metrics` duplicates `calibration_metrics`), and no `precision`/`FNR` metrics. **Missing:** Evaluate `Noir-Detect` on the separate `test` split (`test_recs`) and compute `precision`, `FPR`, `FNR`, `recall`, `F1`.
- **E14** (`NOT_PRESENT` / `L0`): Precision measurement — **Gap:** Without precision, high false-alarm rates under low anomaly prevalence go unmeasured. **Missing:** Compute `precision` and `f1` across combined normal+abnormal held-out `test` split.
- **E16** (`NOT_PRESENT` / `L0`): False negative measurement — **Gap:** Operators must manually infer `1 - detection_recall`. **Missing:** Compute and store `false_negative_rate` and confusion counts (`tp`, `fp`, `tn`, `fn`).
- **E20** (`PARTIAL` / `L2`): Frontend anomaly visualization — **Gap:** No visualization charts, no error banner, no `explanation`/`observed_metrics` drill-down, and `POST` actions send `text/plain` causing HTTP `415` on DRF. **Missing:** Fix `'Content-Type': 'application/json'` header in `handleAction`, add error banner, and render `stat_findings`/baseline chart.
- **E21** (`BROKEN` / `L2`): Anomaly acknowledgement and resolution actions — **Gap:** Frontend anomaly buttons fail silently (no error UI even on 415). **Missing:** Add `headers: { 'Content-Type': 'application/json' }` and UI error handling in `AnomalyWorkspace.tsx`.
- **E23** (`PARTIAL` / `L3`): Live inference integration — **Gap:** `coordinator.py` does not pass `current_timeout_count`, `recovery_duration_s`, or `current_throughput_rps` into `feat_dict`, and `AnomalyDetector` accepts `VALIDATED`/`APPROVED` models even if not `ACTIVE`. **Missing:** Pass complete 6-metric telemetry from `ExecutionTelemetrySummary` into `AnomalyDetector` and enforce `ACTIVE` in prod.
- **E25** (`PARTIAL` / `L2`): Integration with autonomous investigation — **Gap:** No autonomous follow-up diagnostic test selection or root-cause workflow is triggered on anomaly detection. **Missing:** Hook anomaly events to trigger `RUN_DIAGNOSTIC_TEST` or diagnostic campaign items.

### Category F — Noir-Diagnose: Intelligent failure diagnosis

- **F01** (`NOT_PRESENT` / `L0`): Dedicated Noir-Diagnose model or equivalent functionality — **Gap:** No `Noir-Diagnose` model, trainer, or predictor exists. **Missing:** Dedicated `Noir-Diagnose` multi-class ML classifier and diagnostic engine.
- **F02** (`PARTIAL` / `L2`): Failure classification training data — **Gap:** Unused by any ML trainer; not populated for real-world `RegressionExecution` failures. **Missing:** `Noir-Diagnose` dataset loader and real-world human-labeled failure classes.
- **F03** (`NOT_PRESENT` / `L0`): ML-based failure classification — **Gap:** Failure categorization uses hardcoded `if/elif` rules. **Missing:** `NoirDiagnoseTrainer` and `NoirDiagnosePredictor`.
- **F04** (`NOT_PRESENT` / `L0`): Prediction of likely failure categories — **Gap:** No multi-class category probabilities. **Missing:** Multi-class probability output across failure categories.
- **F05** (`PARTIAL` / `L2`): Database failure diagnosis — **Gap:** No DB-specific diagnostic logic. **Missing:** DB diagnostic rules/features over `db_metrics` (pool exhaustion, lock timeouts, connection errors).
- **F06** (`PARTIAL` / `L2`): Network failure diagnosis — **Gap:** Cannot diagnose real network partition vs DNS vs TLS vs congestion beyond configured fault type. **Missing:** Multi-signal network diagnostics.
- **F07** (`PARTIAL` / `L2`): Resource exhaustion diagnosis — **Gap:** Does not measure target host CPU/OOM-killer cgroup events during real regression runs. **Missing:** Target container OOM/cgroup throttling telemetry + diagnostic rules.
- **F08** (`NOT_PRESENT` / `L0`): Application logic failure diagnosis — **Gap:** Cannot isolate application bugs from code diffs or tracebacks. **Missing:** Traceback/assertion-diff analyzer and commit-regression attribution.
- **F09** (`PARTIAL` / `L2`): Dependency failure diagnosis — **Gap:** Cannot pinpoint which downstream dependency failed in a multi-service architecture. **Missing:** Distributed trace / span attribution (`trace_id`/`span_id`) into diagnosis.
- **F10** (`PARTIAL` / `L2`): Configuration-related failure diagnosis — **Gap:** Does not inspect application configuration files (env vars, timeouts, pool sizes). **Missing:** Config-diff correlation and timeout/pool misconfiguration checks.
- **F11** (`PARTIAL` / `L2`): Multi-fault diagnosis — **Gap:** Limited to 2 simulated settings in Noir Lab shop fixture. **Missing:** General multi-fault attribution across real microservices.
- **F12** (`NOT_PRESENT` / `L0`): Ranking of possible causes — **Gap:** Causes are not ranked by empirical evidence strength. **Missing:** Probabilistic/ML cause ranking (`Noir-Diagnose`).
- **F15** (`PARTIAL` / `L3`): Recommended verification experiments — **Gap:** Suggestions are static template mappings, not dynamically parameterized to isolate competing diagnostic hypotheses. **Missing:** Hypothesis-discriminating verification experiment synthesis.
- **F16** (`PARTIAL` / `L3`): Distinction between correlation and causation — **Gap:** Only `breakpoint_campaign.py` performs automated counterfactual control experiments. **Missing:** Automated counterfactual control runs in general chaos/regression workflows.
- **F17** (`NOT_PRESENT` / `L0`): Human feedback on diagnostic correctness — **Gap:** Diagnostic rules and future `Noir-Diagnose` models cannot learn from engineer feedback. **Missing:** `DiagnosticFeedback` model, API endpoint, and UI thumbs-up/down/relabel controls.
- **F18** (`NOT_PRESENT` / `L0`): Diagnosis integration with regression generation — **Gap:** Generated regression drafts do not target the diagnosed root cause specifically. **Missing:** Inject diagnosed root cause and failing component context into draft templates.
- **F19** (`NOT_PRESENT` / `L0`): Diagnosis model evaluation — **Gap:** Rule-based `RootCauseIndicator` accuracy against ground-truth defects is unmeasured. **Missing:** Benchmark evaluation of diagnostic accuracy against `LabExperimentRun` `failure_class` ground truth.

### Category G — Noir-Plan: Intelligent experiment planning

- **G01** (`PARTIAL` / `L2`): Dedicated Noir-Plan model or equivalent functionality — **Gap:** No learned `Noir-Plan` ML model or value-of-information planner exists. **Missing:** Trained or utility-based `Noir-Plan` prioritization model.
- **G04** (`PARTIAL` / `L3`): Recommendations based on historical failures — **Gap:** Ignores `Noir-Predict` failure probabilities when ranking experiments. **Missing:** Use `Noir-Predict` risk scores to rank high-risk experiments first.
- **G07** (`PARTIAL` / `L2`): Risk-based experiment prioritization — **Gap:** Campaign strategies do not prioritize high-risk tests via `Noir-Predict`. **Missing:** ML risk-weighted campaign item ordering.
- **G09** (`PARTIAL` / `L3`): Selection of fault intensity — **Gap:** Real-project `ExperimentRecommendationsView` never adapts intensity based on prior passing/failing intensities. **Missing:** Intensity adaptation for real-app `FaultInjection` experiments.
- **G10** (`PARTIAL` / `L2`): Selection of fault duration — **Gap:** Does not size fault duration to achieve P95/P99 statistical sample gates (`>=10`/`>=20` probes). **Missing:** Sample-count-aware fault duration sizing.
- **G11** (`PARTIAL` / `L2`): Selection of affected services or dependencies — **Gap:** No service topology or critical-path dependency ranking. **Missing:** Service dependency graph discovery (`Lynx` / Docker Compose `depends_on`) for target selection.
- **G12** (`PARTIAL` / `L2`): Selection of combined fault scenarios — **Gap:** Not supported for real `FaultInjection` recommendations or `TestingCampaign`s. **Missing:** Multi-fault scenario selection in `ExperimentRecommendationsView` and `CampaignSafetyEngine`.
- **G13** (`NOT_PRESENT` / `L0`): Experiment cost estimation — **Gap:** Cannot trade off reliability information gain against execution cost. **Missing:** Pre-run cost/duration estimator using historical `duration_ms`.
- **G17** (`PARTIAL` / `L3`): Automatic experiment sequencing — **Gap:** Static test item list fixed at campaign creation (`TestingCampaign` cannot spawn new experiments during run). **Missing:** Dynamic mid-campaign experiment insertion (`NEXT_TEST` / `RUN_DIAGNOSTIC_TEST`).
- **G18** (`PARTIAL` / `L3`): Adaptation of plans to newly observed results — **Gap:** Does not dynamically choose a *different* next fault type or parameter outside `breakpoint_campaign.py`. **Missing:** Online Bayesian/bandit or active-learning experiment planner (`Noir-Plan`).

### Category H — Intelligent test recommendation and selection

- **H03** (`PARTIAL` / `L2`): Git commit analysis — **Gap:** No AST/import dependency analysis or commit-risk scoring. **Missing:** Go unit tests for `cli/cmd/recommend.go` and commit churn/author-risk features.
- **H05** (`PARTIAL` / `L2`): Mapping between source code and regression tests — **Gap:** Does not automatically discover or infer source-to-test mappings (or link `ApprovedRegressionTest` files to source modules). **Missing:** Automated source-to-test mapping via coverage traces or static imports.
- **H06** (`PARTIAL` / `L3`): Automatic test inventory discovery — **Gap:** No automated individual test-case ID extraction (`pytest --collect-only` / `go test -list`) feeding `pr_selection.py`. **Missing:** Test-case level inventory discovery (`--collect-only`) synced to backend.
- **H08** (`NOT_PRESENT` / `L0`): Dependency-aware test selection — **Gap:** Indirect/transitive dependency breakages are missed unless manually encoded in `noir.test-map.json`. **Missing:** Import/dependency graph analysis (`python`, `go`, `ts`) for transitive selection.
- **H09** (`PARTIAL` / `L2`): Risk-based test prioritization — **Gap:** Does not score PR tests with `Noir-Predict`. **Missing:** Integrate `Noir-Predict` risk scoring into PR and campaign test ordering.
- **H12** (`NOT_PRESENT` / `L0`): Execution of recommended test subsets — **Gap:** Developers or CI scripts must manually parse `noir recommend` JSON and invoke `pytest`. **Missing:** `noir recommend --run` or `noir test --recommended` execution flag.
- **H14** (`PARTIAL` / `L2`): Integration with Git repositories — **Gap:** No server-side Git repo/commit metadata sync or webhook receiver. **Missing:** GitHub/GitLab webhook endpoint or CLI commit metadata sync.
- **H15** (`NOT_PRESENT` / `L0`): Integration with pull request workflows — **Gap:** PR authors do not receive automated test-selection comments or PR check annotations. **Missing:** GitHub Actions PR step running `noir recommend` and posting check summaries.
- **H16** (`NOT_PRESENT` / `L0`): CI/CD integration for recommended tests — **Gap:** No CI template or action executes recommended tests. **Missing:** Reusable GitHub Action / CI script invoking `noir recommend --run`.

### Category I — Adaptive execution policy

- **I06** (`PARTIAL` / `L2`): Adaptive attempt allocation — **Gap:** No cross-test budget reallocation (e.g., shifting saved attempts to riskier `CampaignTestItem`s). **Missing:** Dynamic budget reallocation across campaign items.
- **I15** (`PARTIAL` / `L3`): False early-stop analysis — **Gap:** No per-sequence false-early-stop diagnostic list (which `sequence_group_id` failed after stop and what `p_immediate` was). **Missing:** Store detailed false-early-stop cases in `AdaptiveSimulationResult.summary`.
- **I17** (`NOT_PRESENT` / `L0`): Policy versioning — **Gap:** Mutating an `AdaptivePolicy` in place would make historical `AdaptiveDecisionRecord` threshold provenance ambiguous. **Missing:** Immutable versioned `AdaptivePolicy` revisions or threshold snapshot JSON on `AdaptiveDecisionRecord`.
- **I18** (`PARTIAL` / `L3`): Decision reproducibility — **Gap:** Cannot replay an `AdaptiveDecisionRecord` standalone without joining `ShadowPredictionRecord`. **Missing:** Store policy threshold snapshot and link `shadow_record` FK on `AdaptiveDecisionRecord`.
- **I20** (`PARTIAL` / `L3`): Production policy enforcement — **Gap:** `AdaptivePoliciesView.post` allows creating a policy with `approved_environments=['production']` without admin approval, and `CampaignCreateSerializer` doesn't accept `adaptive_policy`. **Missing:** Admin/maintainer gate for enabling `ML_ADAPTIVE` on production environments.

### Category J — Noir-Explore: Intelligent breakpoint discovery

- **J01** (`PARTIAL` / `L2`): Dedicated Noir-Explore component or equivalent functionality — **Gap:** Operates strictly on the in-process simulated `LabApplicationState` dependency; prebuilt `cli/noir` binary is stale vs uncommitted `cli/cmd/lab.go`. **Missing:** Rebuild `cli/noir` binary (`make install`), integrate real-app targets, and wire `Capability.NOIR_EXPLORE` if unifying architecture.
- **J02** (`PARTIAL` / `L2`): Automatic identification of system breaking points — **Gap:** Identifies breaking points only on the synthetic `LabApplicationState._simulate_dependency` formula, not real deployed applications. **Missing:** Real HTTP/Docker workload breaking-point detection.
- **J03** (`PARTIAL` / `L2`): Fault intensity exploration — **Gap:** Only varies `network_delay` intensity; does not sweep packet loss, memory MB, or CPU workers dynamically. **Missing:** Adaptive sweep support for other fault intensities (`loss_percent`, `memory_mb`, `workers`).
- **J05** (`PARTIAL` / `L2`): CPU pressure exploration — **Gap:** Does not search across `workers` values or induce real CPU saturation. **Missing:** Adaptive CPU `workers` search and real `stress-ng` CPU exploration.
- **J06** (`NOT_PRESENT` / `L0`): Memory pressure exploration — **Gap:** Memory pressure breakpoints cannot be explored. **Missing:** Memory-stress breakpoint search dimension (`memory_mb`).
- **J07** (`PARTIAL` / `L2`): Dependency failure exploration — **Gap:** Only targets the simulated `'db'` dependency in `shop_service.py`. **Missing:** Support for `cache` / external HTTP dependency failure exploration and real app dependencies.
- **J14** (`PARTIAL` / `L2`): Configurable latency or reliability thresholds — **Gap:** Cannot set error-rate %, p95 latency, or throughput SLO thresholds. **Missing:** Configurable `max_error_rate_percent` and percentile latency thresholds.
- **J15** (`NOT_PRESENT` / `L0`): Configurable search resolution — **Gap:** Users cannot run coarser (e.g. `25 ms`) or finer (`1 ms`/`5 ms`) searches. **Missing:** Configurable `step_ms` parameter.
- **J28** (`PARTIAL` / `L2`): Breakpoint campaign CLI command — **Gap:** Prebuilt binaries are stale; no Go unit test covers `breakpointCmd`. **Missing:** Rebuild `cli/noir` (`make build`/`make install`) and add Go unit test in `intelligence_phases_test.go`.
- **J31** (`NOT_PRESENT` / `L0`): Breakpoint report visualization — **Gap:** Users can only inspect breakpoint reports as raw JSON in CLI stdout or raw `TestRun.logs` modal. **Missing:** Interactive latency-vs-delay breakpoint chart and control comparison panel in `NoirLabWorkspace.tsx`.
- **J32** (`PARTIAL` / `L1`): Detection or handling of non-monotonic system behavior — **Gap:** An interior failure followed by recovery at `max_delay_ms` produces `no_failure_observed` without sweeping intermediate points. **Missing:** Multi-probe / multi-point monotonicity checks or adaptive grid sampling.
- **J33** (`NOT_PRESENT` / `L0`): Integration with real deployed applications — **Gap:** Cannot find breaking points of real user applications. **Missing:** Adapter connecting the breakpoint planner to `cli/internal/faults` (`tc netem` + `stress-ng` + HTTP probes).
- **J34** (`NOT_PRESENT` / `L0`): Integration with real infrastructure metrics — **Gap:** No real host or container infrastructure telemetry. **Missing:** Integration with `TelemetryIngestionPipeline` and `docker stats`.
- **J35** (`NOT_PRESENT` / `L0`): Traffic-window and percentile-based latency measurements — **Gap:** Single-request mean cannot catch tail-latency (`p95`/`p99`) breaking points under load. **Missing:** Use `noir-lab/workloads/generator.py` traffic windows + `MetricsAggregator` `p95` gating (`>= 10` requests).
- **J36** (`NOT_PRESENT` / `L0`): Multidimensional breakpoint exploration — **Gap:** Cannot automatically discover joint `(delay_ms, workers, loss_percent, memory_mb)` failure boundaries. **Missing:** Multi-dimensional boundary search (e.g., adaptive Pareto frontier / Bayesian contour search).

### Category K — Combined fault intelligence

- **K01** (`PARTIAL` / `L2`): Simultaneous injection of multiple faults — **Gap:** Cannot combine two `apply_fault()` faults simultaneously in `shop_service.py` (overwrites `self.active_fault`), nor inject simultaneous faults in real Docker containers via `noir fault` or `TestingCampaign`. **Missing:** Multi-fault list in `LabApplicationState` and opt-in multi-fault orchestration in `cli/internal/faults/` & `CampaignSafetyEngine`.
- **K11** (`NOT_PRESENT` / `L0`): Sequential fault combinations — **Gap:** Cannot test cascading/compounding sequential faults. **Missing:** Sequential fault-chain scenario runner.
- **K12** (`NOT_PRESENT` / `L0`): Exploration of more than two fault dimensions — **Gap:** Cannot explore 3+ simultaneous impairments (e.g., network delay + packet loss + memory leak + CPU). **Missing:** Multi-fault registry in `LabApplicationState` and N-D search planner.
- **K13** (`NOT_PRESENT` / `L0`): Automatic identification of relevant fault combinations — **Gap:** No automated combination discovery based on architecture/dependencies. **Missing:** Dependency-graph / telemetry-driven fault-combination recommender.
- **K14** (`PARTIAL` / `L2`): Fault interaction analysis — **Gap:** Because `shop_service.py` uses a purely linear additive formula (`2 + 25*w + 0.25*d`), non-linear fault amplification is neither modeled nor analyzed. **Missing:** Super-additive interaction term detection.
- **K16** (`NOT_PRESENT` / `L0`): Regression generation from combined fault failures — **Gap:** Combined fault breakpoints cannot automatically generate regression test drafts. **Missing:** Multi-fault / breakpoint draft template in `templates.py` and `TestDraftView` support for Lab breakpoint `TestRun`s.
- **K17** (`NOT_PRESENT` / `L0`): Combined fault exploration against real applications — **Gap:** Real-app combined chaos testing is blocked by both CLI design and safety checks. **Missing:** Controlled multi-fault lease support in `cli/internal/faults/` and `CampaignSafetyEngine`.

### Category L — Autonomous reliability campaigns

- **L01** (`PARTIAL` / `L3`): Autonomous campaign creation — **Gap:** Not autonomous (user picks tests manually), and `CampaignCreateSerializer` drops `execution_mode` from CLI. **Missing:** Fix `CampaignCreateSerializer` (`execution_mode`, `adaptive_policy_id`, `pinned_model_id`) and optional auto-selection from `PullRequestTestSelection` / `ExperimentRecommendations`.
- **L04** (`PARTIAL` / `L2`): Adaptive selection of subsequent experiments — **Gap:** Test list is frozen in `pinned_snapshot` at `start_campaign`. **Missing:** Dynamic next-experiment selection (`NEXT_TEST`, `RUN_DIAGNOSTIC_TEST`).
- **L05** (`NOT_PRESENT` / `L0`): Autonomous failure investigation — **Gap:** Engineers must manually inspect failures and trigger chaos/regression follow-ups. **Missing:** Autonomous diagnostic follow-up workflow on test failure.
- **L06** (`PARTIAL` / `L2`): Autonomous anomaly investigation — **Gap:** Does not investigate why the anomaly occurred. **Missing:** Anomaly-triggered diagnostic run or automatic draft creation.
- **L07** (`NOT_PRESENT` / `L0`): Campaign hypothesis generation — **Gap:** No structured hypothesis objects on `TestingCampaign`. **Missing:** Structured campaign hypothesis generator tied to fault configs and SLOs.
- **L08** (`PARTIAL` / `L3`): Automated hypothesis verification — **Gap:** No unified hypothesis verdict across autonomous campaigns. **Missing:** Campaign-level hypothesis verification engine.
- **L10** (`PARTIAL` / `L2`): Fault intensity adjustment during campaigns — **Gap:** No dynamic fault-intensity escalation/de-escalation in `TestingCampaign`. **Missing:** Integrate `breakpoint_campaign` numerical exploration into `TestingCampaign`.
- **L15** (`PARTIAL` / `L3`): Campaign checkpointing — **Gap:** No explicit checkpoint export or replay-from-step-K mechanism. **Missing:** Optional step-level checkpoint resume for long multi-stage campaigns.
- **L18** (`NOT_PRESENT` / `L0`): Autonomous generation of regression drafts — **Gap:** Failed experiments or campaign anomalies do not automatically produce draft regressions for human review. **Missing:** Post-failure hook generating `RegressionTestDraft` candidates pending human approval.
- **L19** (`PARTIAL` / `L3`): Human approval checkpoints — **Gap:** No mid-campaign interactive approval checkpoint (`WAITING_FOR_APPROVAL` state). **Missing:** Mid-campaign approval gate for high-blast-radius fault escalation.
- **L21** (`PARTIAL` / `L3`): Campaign integration with Noir-Predict — **Gap:** Missing serializer fields + `coordinator.py` drops `attempt_number` / `timeout_count` / `throughput_rps` from `feat_dict` + `CampaignReport` still logs `ml_model_available=False`. **Missing:** Expose fields in `CampaignCreateSerializer`, hydrate complete `feat_dict`, and update `campaigns/reporting.py`.
- **L23** (`NOT_PRESENT` / `L0`): Campaign integration with Noir-Diagnose — **Gap:** Campaign failures have no automated root-cause diagnosis. **Missing:** `Noir-Diagnose` integration in `CampaignOrchestrator` / `CampaignReport`.
- **L24** (`NOT_PRESENT` / `L0`): Campaign integration with Noir-Plan — **Gap:** Campaigns cannot plan what to test next outside their static item list. **Missing:** Planner-assisted campaign item selection and dynamic test scheduling.
- **L25** (`NOT_PRESENT` / `L0`): Campaign integration with breakpoint exploration — **Gap:** Breakpoint discovery cannot be scheduled or managed as a `TestingCampaign`. **Missing:** Campaign strategy or item type for breakpoint exploration.
- **L26** (`PARTIAL` / `L3`): End-to-end Inject -> Observe -> Analyze -> Generate -> Verify -> Repeat workflow — **Gap:** No single automated orchestrator connects Fault Injection -> Analysis -> Draft Generation -> Verification -> Adaptive Repeat end-to-end. **Missing:** Orchestrator linking `FaultInjection` -> auto-draft proposal -> human approval gate -> `TestingCampaign` fault+regression execution.

### Category M — Noir Lab and training environment

- **M17** (`PARTIAL` / `L3`): Larger training execution profiles — **Gap:** Synchronous execution in HTTP request handler limits scaling to 1000+ run training sweeps. **Missing:** Async background worker execution for large training matrix sweeps.
- **M25** (`PARTIAL` / `L3`): Lab CLI integration — **Gap:** Prebuilt `./cli/noir` binary is out of sync with `cli/cmd/lab.go`; `lab report` prints JSON array instead of summary. **Missing:** Rebuild `cli/noir` and add tests for `lab breakpoint` and `lab report`.
- **M27** (`BROKEN` / `L2`): Lab frontend integration — **Gap:** Browser `POST` buttons fail with DRF HTTP `415`; missing `development`/`extended` profiles and `breakpoint` launcher. **Missing:** Add `'Content-Type': 'application/json'` + `checkAndRefreshToken()` and expose profile selector & breakpoint runner.

### Category N — Telemetry and dataset infrastructure

- **N05** (`PARTIAL` / `L3`): Collection of resource metrics — **Gap:** Target container CPU and memory metrics are missing during real CLI regression/campaign runs. **Missing:** Live `docker stats --no-stream` collector in `cli/internal/telemetry/collector.go` when a container target is active.
- **N06** (`PARTIAL` / `L2`): Collection of dependency metrics — **Gap:** Unused in real CLI runs unless user application pushes OTel spans/metrics. **Missing:** OTel receiver / auto-instrumentation guide for target apps.
- **N07** (`PARTIAL` / `L3`): Collection of retry sequences — **Gap:** Retry counts (`infra_retry_number`) are not surfaced into ML feature dictionaries. **Missing:** Include retry counts in `TemporalFeatureExtractor` and `TelemetryDatasetExport`.
- **N08** (`PARTIAL` / `L3`): Collection of application version information — **Gap:** Container image digest / semver release tag is not recorded. **Missing:** Record Docker image ID/digest in `TestRun` / `ExecutionTelemetrySummary`.
- **N19** (`PARTIAL` / `L3`): Feature consistency between training and inference — **Gap:** Training-serving feature skew on `attempt_number`, `current_timeout_count`, and `current_throughput_rps` during live campaigns. **Missing:** Populate `attempt_number`, `current_timeout_count`, and `current_throughput_rps` in `coordinator.py:861-869` from `item`/`ExecutionTelemetrySummary`.
- **N27** (`PARTIAL` / `L3`): Real-world dataset ingestion — **Gap:** Real-world telemetry cannot yet be fed directly into `ModelTrainView`. **Missing:** Adapter converting `ExecutionTelemetrySummary` + `TestRun` into `LabDatasetVersion`-equivalent training datasets.

### Category O — Machine learning training infrastructure

- **O03** (`PARTIAL` / `L2`): Configurable training parameters — **Gap:** Limited hyperparameter exposure via API/CLI. **Missing:** CLI/API flags for `c_candidates`, `contamination`, `n_estimators`, `random_state`.
- **O04** (`PARTIAL` / `L2`): Algorithm selection — **Gap:** Cannot switch between alternative classifiers/detectors (e.g., RandomForest, HistGradientBoosting, OneClassSVM). **Missing:** Algorithm choice parameter per capability.
- **O05** (`PARTIAL` / `L3`): Hyperparameter configuration — **Gap:** Fixed `max_iter=1000` and `n_estimators=60`; `contamination` not exposed in CLI. **Missing:** Configurable hyperparameter search space.
- **O07** (`PARTIAL` / `L3`): Model evaluation pipeline — **Gap:** `NoirDetectTrainer` has no held-out `test` split evaluation. **Missing:** Separate `test` split evaluation and `precision`/`F1`/`FNR` for `Noir-Detect`.
- **O15** (`PARTIAL` / `L3`): Independent test datasets — **Gap:** `Noir-Detect` has no independent `test` split evaluation. **Missing:** Score `test_recs` separately in `NoirDetectTrainer`.
- **O16** (`PARTIAL` / `L3`): Automated model quality gates — **Gap:** `+0.02` slack permits models worse than constant prevalence; `Noir-Detect` gate ignores FPR ceiling (e.g., FPR <= 0.20). **Missing:** Stricter multi-metric gates (beat `rule_based` or `constant_prevalence`, min positives, max FPR).
- **O22** (`NOT_PRESENT` / `L0`): Training job tracking — **Gap:** Large future datasets could hit HTTP gateway timeouts (e.g., 30s–120s) without async job tracking. **Missing:** `TrainingJob` model + background worker + `GET /ml/jobs/<id>/`.

### Category P — Model registry and MLOps

- **P16** (`PARTIAL` / `L3`): Model comparison — **Gap:** Does not support `Noir-Detect` recall/FPR comparison cleanly and has no frontend UI. **Missing:** `Noir-Detect` recall/FPR comparison branch in `registry.py` and UI comparison modal.
- **P27** (`PARTIAL` / `L3`): Safe concurrent deployment behavior — **Gap:** `CampaignCreateSerializer` doesn't expose `pinned_model`, and `AnomalyDetector` doesn't lock/pin a `Noir-Detect` model per campaign. **Missing:** Expose `pinned_model_id` in `CampaignCreateSerializer` and run production DB on Postgres.
- **P29** (`PARTIAL` / `L3`): Model registry CLI commands — **Gap:** `noir model list` filters out `Noir-Detect` by default due to shared `capability` variable (`L23,46,79,192`); `list`/`inspect`/`approve`/`shadow`/`quarantine` lack unit tests in `intelligence_phases_test.go`. **Missing:** Fix shared `capability` var and add unit tests for all `noir model` subcommands.
- **P31** (`BROKEN` / `L2`): Model registry frontend interface — **Gap:** All mutating buttons fail with 415 in browser; missing monitoring, compare, rollback, and audit trail UI. **Missing:** Add `'Content-Type': 'application/json'` + `checkAndRefreshToken()`, and add Monitor/Compare/Rollback/Drift panels.

### Category Q — Model monitoring and continuous learning

- **Q01** (`PARTIAL` / `L3`): Runtime model inference monitoring — **Gap:** Only runs on demand via API/CLI; `Noir-Detect` does not emit `ShadowPredictionRecord`s so monitoring for `Noir-Detect` always sees `sample_count=0` (`dev.sqlite3` `ModelDriftReport #1`). **Missing:** Automatic periodic/post-campaign monitoring trigger and `Noir-Detect` score-drift tracking.
- **Q05** (`NOT_PRESENT` / `L0`): Prediction drift detection — **Gap:** Unlabeled prediction shifts (output probability collapse or skew) are not directly flagged if features shift subtly. **Missing:** Compute PSI/KS between calibration predicted probabilities and live `ShadowPredictionRecord.calibrated_probability`.
- **Q06** (`PARTIAL` / `L3`): Model performance degradation detection — **Gap:** `ShadowPredictionRecord.observed_outcome` is not automatically populated when `NoirPredictPredictor` runs during `TestingCampaign` (`coordinator.py` calls `decide` for the *current* completed attempt, not backfilling the *prior* attempt's `ShadowPredictionRecord`!). **Missing:** Automatic `observed_outcome` backfill on `ShadowPredictionRecord` in `coordinator.py` when the next attempt finishes.
- **Q07** (`PARTIAL` / `L2`): Calibration degradation detection — **Gap:** No explicit `ece` threshold check or `calibration_delta` alert rule. **Missing:** Explicit `ece` degradation threshold (`live_ece - base_ece > threshold`).
- **Q08** (`NOT_PRESENT` / `L0`): Configurable monitoring thresholds — **Gap:** Operators cannot tune drift sensitivity per project. **Missing:** Project/policy-level `psi_warning_threshold`, `psi_critical_threshold`, and `brier_degradation_threshold`.
- **Q13** (`NOT_PRESENT` / `L0`): Monitoring dashboard — **Gap:** Operators cannot view drift reports or run monitoring from the web UI. **Missing:** Drift monitoring tab/panel in `ModelRegistryWorkspace.tsx`.
- **Q14** (`PARTIAL` / `L2`): Drift alert generation — **Gap:** Users are not proactively notified when critical drift occurs. **Missing:** Emit `accounts.Notification` (or webhook/WS alert) when `alert_level == 'critical'`.
- **Q15** (`PARTIAL` / `L3`): Automatic model quarantine after degradation — **Gap:** Because `auto_quarantine` defaults to `False` and monitoring is manual, a critically drifted champion can stay `ACTIVE` indefinitely. **Missing:** Automatic post-campaign drift check with configurable auto-quarantine policy.
- **Q17** (`NOT_PRESENT` / `L0`): Automatic rollback policy — **Gap:** Rollback always requires manual operator action. **Missing:** Optional `auto_rollback_on_quarantine` policy setting (preferring safe deterministic fallback by default).
- **Q18** (`NOT_PRESENT` / `L0`): Scheduled retraining — **Gap:** Retraining is 100% manual (`POST /ml/models/train/` or `noir model train`). **Missing:** Background task scheduler (Celery/Django-Q/cron) + retraining management command.
- **Q19** (`NOT_PRESENT` / `L0`): Drift-triggered retraining — **Gap:** No closed-loop drift-to-retrain pipeline. **Missing:** Optional candidate-retraining hook (registering a `VALIDATED` challenger for human approval, never auto-activating).
- **Q20** (`NOT_PRESENT` / `L0`): Continuous learning from newly completed experiments — **Gap:** Models remain static snapshots of `LabDatasetVersion` until manually retrained on Lab data. **Missing:** Real-run dataset builder + gated candidate retraining pipeline.
- **Q21** (`PARTIAL` / `L2`): Human feedback incorporation — **Gap:** Human feedback is write-only audit metadata, not a learning signal. **Missing:** Incorporate `DISMISSED` false-positive and confirmed `RESOLVED` anomaly events into `NoirDetectTrainer` calibration/retraining.
- **Q22** (`NOT_PRESENT` / `L0`): Dataset refresh pipeline — **Gap:** Datasets become stale as new experiments execute. **Missing:** Incremental or scheduled dataset refresh pipeline.
- **Q23** (`PARTIAL` / `L3`): Retraining validation gates — **Gap:** No automated retraining workflow enforces champion-beating before candidate registration. **Missing:** Automated retraining gate requiring challenger > champion on shared held-out data.
- **Q24** (`PARTIAL` / `L3`): Champion-versus-challenger evaluation before replacement — **Gap:** An operator can deploy an `APPROVED` challenger that is worse than the current champion. **Missing:** Record comparison result on `RegisteredModel` and optionally enforce beat-champion check before `ACTIVE`.
- **Q25** (`NOT_PRESENT` / `L0`): Dedicated Noir-Learn component or equivalent functionality — **Gap:** No automated dataset refresh -> retrain -> shadow -> gated promotion loop. **Missing:** `Noir-Learn` orchestrator managing continuous dataset refresh and challenger validation.

### Category R — Removal of external AI dependencies

- **R06** (`PARTIAL` / `L2`): Local replacement for diagnostic decisions — **Gap:** No ML diagnosis model (`Noir-Diagnose`) exists yet; general regression failures only get message-count summaries. **Missing:** Local `Noir-Diagnose` multi-class model.
- **R07** (`PARTIAL` / `L3`): Local replacement for experiment planning decisions — **Gap:** Heuristic coverage-gap & 1D numerical search only; no ML utility planner. **Missing:** Local `Noir-Plan` prioritization model.
- **R08** (`PARTIAL` / `L3`): Local alternative for regression generation — **Gap:** Cannot parse arbitrary natural-language specs or synthesize complex multi-step test bodies automatically. **Missing:** Optional local small language model (SLM) or expanded local NLP grammar if arbitrary NL parsing is required.
- **R14** (`PARTIAL` / `L4`): Functionality without network connectivity — **Gap:** Target containers lacking `tc` trigger `docker run` pulling `gaiadocker/iproute2` or `alpine` (`apk add`); default CLI URL points to remote host unless `--local` is used. **Missing:** Pre-built local netem sidecar image / offline warning when `tc` image is missing locally.
- **R15** (`PARTIAL` / `L2`): Optional provider abstraction — **Gap:** Abstraction exists in `apps/intelligence`, while actual ML models in `apps/ml_models` bypass it. **Missing:** Adapter registering `NoirPredictPredictor` into `default_registry`.

### Category S — CLI intelligence integration

- **S02** (`PARTIAL` / `L2`): CLI command: `noir test` — **Gap:** Missing `'status'` field causes failed test runs to be stored as `'passed'` on backend; no `--json` flag. **Missing:** Add `'status': 'passed'|'failed'` in `test.go:77-86` and add unit test.
- **S04** (`PARTIAL` / `L3`): CLI command: `noir regression --ai-loop` — **Gap:** Disconnected from `ml_models` (`Noir-Predict`), so `--ai-loop` runs deterministic fixed-budget policy only. **Missing:** Wire `LoopReview` / `DeterministicExecutionController` to `NoirPredictPredictor` when an `ACTIVE` model exists.
- **S06** (`PARTIAL` / `L3`): CLI command: `noir campaign` — **Gap:** `campaign create --mode` is ignored by backend; `campaign report` ignores `--json` (always JSON); `campaign run` exits `0` cleanly or `1` on failure/cancel/abort. **Missing:** Add `execution_mode` and `--policy-id` support to `CampaignCreateSerializer` and `campaign create`.
- **S11** (`PARTIAL` / `L2`): CLI command: `noir lab breakpoint` — **Gap:** Prebuilt binaries stale; missing unit test in `intelligence_phases_test.go`. **Missing:** Rebuild `cli/noir` (`make build` / `make install`) and add registration/execution test.
- **S15** (`BROKEN` / `L2`): CLI command: `noir model list` — **Gap:** Default invocation silently omits `Noir-Detect` models; always dumps raw JSON. **Missing:** Give `listModelCmd` its own `listCapability` string variable and add formatted summary table.
- **S28** (`PARTIAL` / `L3`): CLI command: `noir fault` (`list|containers|inject|listen`) (discovered) — **Gap:** `fault inject` silently drops backend telemetry/report upload when daemon isn't running. **Missing:** Pass `allow_offline=true` or warn user in `fault inject`, and add `fault_test.go`.
- **S31** (`PARTIAL` / `L2`): CLI command: `noir run` (discovered) — **Gap:** Missing `'status'` field in `POST /api/project/test-runs/` payload (`L259-268`); not wired to `TelemetryIngestView` or `JUnitImport`. **Missing:** Send explicit `'status'` field and ingest structured telemetry.

### Category T — Frontend intelligence features

- **T04** (`PARTIAL` / `L3`): AI failure analysis interface — **Gap:** Hardcoded `8.15` latency fallback masks missing baselines in report UI. **Missing:** Remove `8.15`/`8.0` fallback constants and display `'Unavailable'`.
- **T07** (`PARTIAL` / `L2`): Failure probability visualization — **Gap:** No Recharts probability curve or reliability calibration plot. **Missing:** Calibration curve & risk trajectory charts.
- **T08** (`PARTIAL` / `L2`): Anomaly detection dashboard — **Gap:** Missing charts, missing baseline comparison modal, missing error handling, and broken `POST` headers. **Missing:** Fix `POST` `Content-Type` header, add error alert, and render `stat_findings` + baseline bounds.
- **T09** (`BROKEN` / `L1`): Anomaly event management — **Gap:** Browser buttons fail silently with HTTP 415. **Missing:** Add `headers: { 'Content-Type': 'application/json' }` and UI error banner in `AnomalyWorkspace.tsx`.
- **T12** (`PARTIAL` / `L3`): Campaign creation and management — **Gap:** No UI controls to select `execution_mode` (`ML_ADAPTIVE`/`STATISTICAL_ADAPTIVE`) or `adaptive_policy`. **Missing:** Policy & mode selector once `CampaignCreateSerializer` supports them.
- **T15** (`NOT_PRESENT` / `L0`): Breakpoint campaign visualization — **Gap:** Breakpoint campaigns are CLI/API-only; UI shows them only as raw `TestRun.logs` text. **Missing:** Breakpoint runner form + Recharts latency curve + control comparison table in `NoirLabWorkspace.tsx`.
- **T16** (`NOT_PRESENT` / `L0`): Combined fault visualization — **Gap:** Users cannot visually compare single vs combined fault behavior. **Missing:** 3-bar comparison chart (`CPU-only`, `Delay-only`, `Combined`) in `NoirLabWorkspace.tsx`.
- **T17** (`BROKEN` / `L2`): Dataset management interface — **Gap:** Broken POST headers in `NoirLabWorkspace.tsx`; missing Lab dataset validate/export actions. **Missing:** Fix `'Content-Type': 'application/json'` in `NoirLabWorkspace.tsx` and add profile/validate/export UI.
- **T18** (`BROKEN` / `L1`): Model training interface — **Gap:** Browser clicks fail with HTTP 415; cannot pick `dataset_id` or `contamination`. **Missing:** Add `'Content-Type': 'application/json'` and dataset selector.
- **T19** (`PARTIAL` / `L2`): Model registry interface — **Gap:** No loading indicator; mutating buttons broken (`415`); missing `ModelDetailView` drill-down. **Missing:** Add loading skeleton, fix POST headers, add model detail/event modal.
- **T20** (`PARTIAL` / `L2`): Model evaluation dashboard — **Gap:** Broken `Run Simulation` POST header; no visual baseline comparison or ROC/calibration charts. **Missing:** Fix `Content-Type` header and add baseline comparison + calibration charts.
- **T21** (`BROKEN` / `L1`): Model approval and deployment interface — **Gap:** All model approval/deployment/quarantine actions fail in browser. **Missing:** Add `'Content-Type': 'application/json'` and `checkAndRefreshToken()`.
- **T22** (`NOT_PRESENT` / `L0`): Drift monitoring interface — **Gap:** Monitoring is CLI/API-only. **Missing:** Drift monitoring panel + PSI bar chart + `Monitor` trigger button in `ModelRegistryWorkspace.tsx`.
- **T23** (`NOT_PRESENT` / `L0`): Model comparison interface — **Gap:** Model comparison is CLI/API-only. **Missing:** Challenger-vs-champion comparison modal/table in `ModelRegistryWorkspace.tsx`.
- **T24** (`BROKEN` / `L1`): Model rollback and quarantine interface — **Gap:** Neither quarantine nor rollback works in the web UI. **Missing:** Fix `Content-Type` header for Quarantine and add Rollback button calling `/ml/models/rollback/`.
- **T25** (`PARTIAL` / `L3`): Reliability intelligence dashboard — **Gap:** Broken `POST` headers in 3 workspaces, synthetic fallback on `ProjectAnalyticsPage` error, and `CompanyProjectDetail` renders mock project on API failure without `setError` (`L136-172`). **Missing:** Fix broken POST headers, remove synthetic project fallbacks on errors, and expose all workspaces cleanly.
- **T26** (`PARTIAL` / `L3`): Loading, empty and error states — **Gap:** Silent mock data fallbacks on Admin/Company pages and missing error states in `AnomalyWorkspace` / `FaultInjectionPanel` history. **Missing:** Remove `DEMO_*`/`fallbackUsers` hardcoded fallbacks and add uniform loading/error states across all components.
- **T27** (`PARTIAL` / `L3`): Actual API connectivity instead of mock data — **Gap:** Error-path mock fallbacks mislead users when API calls fail (and `AdminManageUsers` also embeds a hardcoded personal username/email in `fallbackUsers`). **Missing:** Delete all hardcoded mock fallbacks from production React pages.

### Category U — Real-world reliability and production integration

- **U01** (`PARTIAL` / `L3`): Intelligence features operating against real applications — **Gap:** No real-app training pipeline for `Noir-Predict`/`Noir-Detect`, no real-app breakpoint search, and `Noir-Diagnose`/`Noir-Plan` ML models are absent. **Missing:** Train/validate ML models on real-application telemetry and port breakpoint discovery to Docker targets.
- **U05** (`NOT_PRESENT` / `L0`): Real dependency failure injection — **Gap:** Dependency-level fault scenarios from Noir Lab cannot be injected into real external applications (only container-wide network/stop faults). **Missing:** Sidecar HTTP/TCP proxy fault injector (Toxiproxy-style) or DNS/iptables target-port filtering.
- **U06** (`PARTIAL` / `L3`): Real application telemetry collection — **Gap:** Missing real target container CPU/memory/IO stats during `noir regression` / `noir campaign`. **Missing:** `docker stats` telemetry sampler in `cli/internal/telemetry`.
- **U07** (`PARTIAL` / `L3`): Actual latency measurement — **Gap:** `breakpoint_campaign.py` does not measure actual HTTP latency. **Missing:** Real HTTP probing mode in `breakpoint_campaign.py`.
- **U09** (`PARTIAL` / `L3`): Traffic-window-based reliability analysis — **Gap:** No continuous background traffic-window monitor for live production services. **Missing:** Continuous window aggregator or Prometheus/OTel puller.
- **U10** (`PARTIAL` / `L3`): Application health monitoring — **Gap:** No continuous synthetic probe scheduler. **Missing:** Optional background probe daemon or external monitor ingestion.
- **U11** (`PARTIAL` / `L2`): Integration with application observability systems — **Gap:** Does not expose standard OTLP HTTP `/v1/traces` etc. or integrate with Prometheus/Grafana/Datadog. **Missing:** Standard OTLP receiver endpoints or Prometheus query adapter.
- **U12** (`PARTIAL` / `L2`): Distributed tracing integration — **Gap:** Parent-child span hierarchy and cross-service trace correlation are unused. **Missing:** Trace-tree correlation in `Noir-Diagnose` and UI.
- **U13** (`PARTIAL` / `L2`): Metrics and logs correlation — **Gap:** Frontend `TelemetryWorkspace.tsx` doesn't show `StructuredLogEvent`s alongside run metrics, and `AnomalyDetector` ignores `StructuredLogEvent`. **Missing:** Log-rate spike feature in `AnomalyDetector` and log panel in `TelemetryWorkspace.tsx`.
- **U14** (`PARTIAL` / `L2`): Git repository integration — **Gap:** Requires local `.git` checkout; no GitHub/GitLab app or webhook. **Missing:** Git webhook / GitHub App integration.
- **U15** (`NOT_PRESENT` / `L0`): Pull request integration — **Gap:** No automated PR workflow. **Missing:** GitHub Action posting `noir recommend` results as PR comments/checks.
- **U16** (`PARTIAL` / `L2`): CI/CD reliability gates — **Gap:** Critical AI/ML/Campaign/Telemetry apps are NOT tested in CI! **Missing:** Update `.github/workflows/verify.yml` to run `manage.py test apps` (all apps) and publish CI gate templates.
- **U17** (`PARTIAL` / `L2`): Automated regression execution in CI — **Gap:** No `NOIR_API_TOKEN` / service-account token auth for headless CI runners! **Missing:** API token / service-account auth support in backend & `cli/internal/auth/storage.go`.
- **U18** (`NOT_PRESENT` / `L0`): Intelligent test selection in CI — **Gap:** Intelligent test selection is manual. **Missing:** CI token auth + `noir recommend --run`.
- **U19** (`PARTIAL` / `L3`): Background experiment execution — **Gap:** No server-side Celery/RQ worker for long Lab/ML jobs. **Missing:** Server-side background task queue for `LabExperimentRunner` and `ModelTrainView`.
- **U24** (`NOT_PRESENT` / `L0`): Real-world benchmarking — **Gap:** Real-world predictive accuracy, adaptive savings without missed regressions, and anomaly FPR on production microservices are unmeasured. **Missing:** Real-application benchmark suite across external microservices.
- **U25** (`PARTIAL` / `L2`): Validation against multiple application architectures — **Gap:** Regression code generation (`render`) is pytest-only; Lab fixtures are Python-only. **Missing:** Multi-architecture Lab fixtures (Node/Go/Java + DB) and non-Python regression generators.

### Category V — Safety, security and governance

- **V01** (`PARTIAL` / `L3`): Authentication enforcement — **Gap:** `RegisterView.post` allows setting a password on an existing OAuth-only account by email without verification. **Missing:** Reject `RegisterView.post` with `400` whenever `User` with that email already exists.
- **V03** (`PARTIAL` / `L2`): Role-based access control — **Gap:** Critical RBAC privilege escalation: pending/rejected companies can set `status='approved'` via PATCH. **Missing:** Add `'status'` to `CompanyProfileSerializer.Meta.read_only_fields` immediately.
- **V05** (`PARTIAL` / `L3`): Sensitive log redaction — **Gap:** Raw logs from `noir test`, `noir run`, and `noir fault` could persist unredacted tokens/URLs/emails in `TestRun.logs` or `FaultInjectionLog.message`. **Missing:** Apply `redact_sensitive()` on `TestRun.logs` and `FaultInjectionLog` ingestion.
- **V08** (`PARTIAL` / `L2`): Generated code sandboxing — **Gap:** No container/cgroup/seccomp sandbox around `pytest` execution. **Missing:** Containerized pytest runner.
- **V09** (`PARTIAL` / `L3`): Protection against arbitrary command execution — **Gap:** `noir test`/`noir run` accept arbitrary user shell commands locally (intended CLI runner behavior). **Missing:** None for local CLI; keep backend completely free of arbitrary command execution.
- **V11** (`PARTIAL` / `L3`): Human approval before dangerous experiments — **Gap:** Single developer can self-authorize `production_authorized` on a campaign. **Missing:** Require company/admin/owner role or two-person approval for `production_authorized`.
- **V21** (`PARTIAL` / `L3`): Model artifact security — **Gap:** Missing runtime `verify_artifact_integrity` check in `AnomalyDetector.assess`. **Missing:** Add `verify_artifact_integrity` call inside `AnomalyDetector.assess`.
- **V22** (`PARTIAL` / `L3`): Dataset privacy protection — **Gap:** Hardcoded personal usernames/emails in `seed_production_demo.py` and `AdminManageUsers.tsx`. **Missing:** Remove hardcoded personal identifiers from `AdminManageUsers.tsx` and `seed_production_demo.py`.
- **V25** (`PARTIAL` / `L3`): Rate limiting — **Gap:** `1200/min` on synchronous `ModelTrainView` / `LabCampaignRunView` allows easy CPU/worker exhaustion DoS by an authenticated user. **Missing:** Dedicated strict `ScopedRateThrottle` (e.g. `10/min`) on `/ml/models/train/`, `/lab/campaigns/`, `/lab/breakpoint/`.

### Category W — Benchmarking and validation

- **W06** (`NOT_PRESENT` / `L0`): Noir-Diagnose tests — **Gap:** No diagnostic classification tests. **Missing:** `Noir-Diagnose` unit and evaluation tests once implemented.
- **W07** (`PARTIAL` / `L2`): Noir-Plan tests — **Gap:** No ML planner or cost/utility planning tests. **Missing:** `Noir-Plan` evaluation tests.
- **W16** (`PARTIAL` / `L3`): Security and authorization tests — **Gap:** Missing regression tests for `CompanyProfileSerializer` read-only `status` and duplicate-email registration. **Missing:** Fix `V01`/`V03` and add security regression tests in `accounts/tests.py`.
- **W17** (`PARTIAL` / `L3`): CLI integration tests — **Gap:** Several commands untested; no live CLI <-> Django server integration test. **Missing:** Unit tests for `recommend`, `lab breakpoint`, `model list` and live CLI-to-Django smoke test.
- **W18** (`NOT_PRESENT` / `L0`): Frontend integration tests — **Gap:** Zero React component or API-mock integration tests. **Missing:** Add Vitest + React Testing Library tests verifying `apiFetch` headers and error/empty/loading states.
- **W19** (`PARTIAL` / `L1`): End-to-end workflow tests — **Gap:** No end-to-end browser coverage of any AI/intelligence workflow. **Missing:** Playwright/Selenium E2E suite against ephemeral backend/frontend covering the 8 workflows.
- **W20** (`PARTIAL` / `L2`): Performance benchmarks — **Gap:** No regression thresholds or load benchmarks for concurrent campaigns/WebSockets/large datasets. **Missing:** Repeatable latency/throughput benchmark suite.
- **W21** (`NOT_PRESENT` / `L0`): ML inference latency benchmarks — **Gap:** Inference latency bounds are unverified under load. **Missing:** Microbenchmark asserting `predict()` / `assess()` p95 < 5 ms.
- **W22** (`PARTIAL` / `L3`): Model accuracy and quality benchmarks — **Gap:** Limited to single-seed 80-row Lab test fixture. **Missing:** Multi-seed, multi-architecture accuracy benchmark suite.
- **W23** (`PARTIAL` / `L3`): Adaptive versus fixed execution benchmarks — **Gap:** Synthetic Lab sequences with `attempts_independent=True` only. **Missing:** Real-world adaptive vs fixed benchmark on non-synthetic test suites.
- **W24** (`NOT_PRESENT` / `L0`): Search efficiency benchmarks — **Gap:** No search-efficiency comparison metrics. **Missing:** Benchmark comparing linear prediction step counts vs binary/exhaustive sweep across all 6 Lab variants.
- **W25** (`NOT_PRESENT` / `L0`): Fault detection coverage benchmarks — **Gap:** Fault-detection coverage across defect classes is unmeasured systematically. **Missing:** Cross-variant fault-detection coverage matrix benchmark.
- **W26** (`NOT_PRESENT` / `L0`): Failure discovery efficiency benchmarks — **Gap:** Failure-discovery efficiency is unmeasured. **Missing:** Simulation benchmark comparing random vs prioritized test/experiment ordering.
- **W27** (`NOT_PRESENT` / `L0`): Synthetic versus real-world evaluation — **Gap:** Sim-to-real transfer gap is completely unknown. **Missing:** Evaluation script/test scoring Lab-trained `Noir-Predict`/`Noir-Detect` on `TelemetryDatasetExport` from real projects.
- **W28** (`PARTIAL` / `L3`): Reproducible benchmark execution — **Gap:** No standalone `benchmarks/` suite emitting standardized JSON/Markdown benchmark artifacts. **Missing:** Dedicated `benchmarks/` runner script.
- **W29** (`PARTIAL` / `L2`): CI-integrated automated verification — **Gap:** All Phase 7–14 AI/ML/Campaign/Lab/Telemetry tests can break without failing CI! **Missing:** Change `.github/workflows/verify.yml:22` from `python manage.py test apps.projects` to `python manage.py test apps`.


---

## Section 16 — Technical Debt and Integration Problems

1. **Dead / Unused / Stale Artifacts:**
   - `backend/apps/intelligence/models.py:6`: unused import `build_legacy_compatible_fields`.
   - `frontend/package-lock.json` & `frontend/bun.lock`: unreferenced stale `@google/genai` entry.
   - `test/test_experiment_engine.py`: referenced in `README.md:378` and cached in `test/__pycache__/`, but deleted from disk.
   - `test/suites/test_01_user_login.py`: incomplete test ending before clicking submit; `test/README.md` mismatches `test/run_tests.py` flags and suite count.
   - Prebuilt `./cli/noir` and `~/.local/bin/noir`: stale relative to uncommitted `cli/cmd/lab.go` (`breakpoint` missing in binary).
   - `cli/README.md`: omits Phases 7–14 commands and states Go 1.22+ vs `go.mod` `1.27.0`.
   - `accounts/models.py:7-10`: `User.Role` omits `'admin'` choice even though `users/permissions.py:11` and `projects/views.py:30` check `role == 'admin'`.
2. **Duplicate Intelligence Implementations & Split Engines:**
   - Phase 7 `intelligence/controller.py` + `NoirPolicyEngine` vs Phase 13 `ml_models/adaptive_engine.py` + `AdaptiveDecisionArbiter` (separate decision models `ExecutionDecision` vs `AdaptiveDecisionRecord`, separate explanation formats, `LoopReview` never calls `NoirPredictPredictor`).
   - Feature construction split between `lab/runner.py:338-350` and `campaigns/coordinator.py:854-869` (causing training-serving skew on `attempt_number`, `current_timeout_count`, `current_throughput_rps`).
3. **Disconnected Components:**
   - `CampaignCreateSerializer` omits `execution_mode`, `adaptive_policy`, and `pinned_model`, disconnecting CLI `--mode` and frontend campaign creation from `ML_ADAPTIVE`/`STATISTICAL_ADAPTIVE`.
   - `TelemetryDatasetExport` (`apps/telemetry`) is not connected to `NoirPredictTrainer` / `NoirDetectTrainer`.
   - `LabBreakpointView` is disconnected from `TestingCampaign`, `FaultInjection`, `TestDraftView`, and `NoirLabWorkspace.tsx`.
   - `AnomalyEvent` (`DISMISSED`/`RESOLVED`) feedback is disconnected from `NoirDetectTrainer`.
   - `Capability.NOIR_DIAGNOSE`, `Capability.NOIR_PLAN`, `Capability.NOIR_EXPLORE`, `Capability.NOIR_LEARN` in `intelligence/contracts.py` are disconnected from `apps/ml_models` and `noir-lab/breakpoint_campaign.py`.
4. **Broken Frontend & CLI Integrations:**
   - `AnomalyWorkspace.tsx`, `ModelRegistryWorkspace.tsx`, and `NoirLabWorkspace.tsx` omit `'Content-Type': 'application/json'` on `POST` calls through `apiFetch` -> DRF HTTP `415`.
   - `cli/cmd/ml_commands.go:23,46,79,192` shared `capability` variable hides `Noir-Detect` in `noir model list`.
   - `cli/cmd/test.go` and `cli/cmd/run.go` omit `'status'` on `POST /test-runs/`, marking failed runs as `passed`.
   - `cli/cmd/fault.go:250-262` silently ignores `400 daemon_inactive` when `fault listen` isn't running.
   - `AdminManageUsers.tsx:324` calls nonexistent `POST /api/user/`.
   - `accounts/services/github.py:37,88` returns unimported `Response(...)` on error (`NameError`).
5. **Hardcoded Results & Mock Fallbacks:**
   - `campaigns/reporting.py:122-123` hardcodes `engine_mode='deterministic_local_policy'` and `ml_model_available=False`.
   - `ml_models/simulator.py:117` hardcodes `false_early_stops=failures_missed` and `L83` hardcodes `attempts_independent=True`.
   - `AdminDashboard.tsx`, `AdminManageUsers.tsx`, `CompanyProjectDetail.tsx`, `ProjectAnalyticsPage.tsx`, `ChaosExperimentReportPage.tsx` (`8.15`/`8.0`), and `ProjectReportsPage.tsx` (`70`/`68`/`8.15`) contain hardcoded fallbacks.
6. **Weak Evaluation & Quality Gates:**
   - `NoirDetectTrainer` duplicates `calibration_metrics` into `test_metrics` (`detect_pipeline.py:237`) and omits `precision`/`FNR`.
   - `NoirPredictTrainer` allows `brier_score <= constant_prevalence + 0.02` without requiring `roc_auc`, min test positives, or beating `rule_based`.
   - `compare_champion_vs_challenger` is advisory (not enforced before `ACTIVE`) and breaks (`None`) for `Noir-Detect`.
7. **Security & Privacy Weaknesses:**
   - `CompanyProfileSerializer` exposes writable `status` (company self-approval escalation).
   - `RegisterView.post` allows overwriting password on existing OAuth user by email without verification.
   - `AnomalyDetector.assess` does not verify `artifact_sha256` before scoring `IsolationForest` JSON.
   - `pytest` runs unsandboxed on host in `noir regression` & `noir campaign run`.
   - `TestRun.logs` and `FaultInjectionLog` bypass `redact_sensitive()`.
   - Heavy sync endpoints (`/ml/models/train/`, `/lab/campaigns/`, `/lab/breakpoint/`) lack tight throttling (`1200/min`).
   - `seed_production_demo.py` and `AdminManageUsers.tsx` contain hardcoded personal usernames/emails and demo password.

---

## Section 17 — Production Readiness Assessment

| Feature Family | Functional Correctness | Integration Completeness | Runtime Reliability | Scalability | Security | Observability | Recovery Behavior | Model Quality | Reproducibility | Operational Maintainability | Classification |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Core Deterministic Regression & Case History** (`projects/regression_*`, `requirements.py`, `case_history.py`, `pr_selection.py`) | High (templates & JUnit/PR math tested) | Good (API + CLI + UI; missing draft reject & PR `--run`) | Good | Good (bounded 1MB XML, 5000 cases) | Moderate (host `pytest` unsandboxed; `LoopReview` executor restriction) | Good (`ExecutionDecision`, `TestRun`) | N/A | N/A | High | Good | **Development-ready / Demonstration-ready** (needs pytest sandboxing for Production) |
| **Chaos Execution & Reporting Engine** (`cli/internal/faults`, `chaos_reporting.py`) | High (sample gates, null preservation, RTO verified) | Good (`fault listen` + WS; `fault inject` silent 400 caveat) | Good | Moderate (single worker `fault listen`) | Moderate (real Docker `tc`/stress; raw `FaultInjectionLog` unredacted) | High (live WS logs + statistical findings) | High (`Rollback()` + cleanup) | N/A | High | Good | **Development-ready / Demonstration-ready** |
| **Autonomous Campaigns** (`apps/campaigns`, `cli/cmd/campaign.go`) | High (state machine & budget atomicity tested) | Partial (`CampaignCreateSerializer` omits `execution_mode`/`adaptive_policy`; no live fault execution inside `campaign run`) | High (lease fencing & reconcile) | Moderate (needs Postgres row locks in prod) | High (`CampaignSafetyEngine`, SHA-256) | High (`CampaignEvent`, `CampaignReport`) | High (`reclaim_expired_leases`, cleanup gate) | N/A | High | Good | **Development-ready** (Production-ready for fixed-budget pytest after serializer/CI fixes) |
| **Noir Lab & Breakpoint Discovery** (`apps/lab`, `noir-lab/`) | High (reproducible seeds, exact math verified) | Partial (`NoirLabWorkspace.tsx` POSTs broken 415; prebuilt CLI missing `breakpoint`) | Good (isolated `127.0.0.1` + `finally` cleanup) | Low (sync HTTP requests; single-proc fixture) | High (`prod` blocked; `127.0.0.1`) | Moderate (`TestRun` + `LabExperimentRun`) | High | N/A | High | Good | **Prototype-ready / Demonstration-ready** (explicitly Lab-only) |
| **Noir-Predict & Noir-Detect ML + Registry** (`apps/ml_models`, `apps/telemetry`) | Moderate (`NoirDetect` missing independent test split; `coordinator.py` feature skew) | Partial (`LoopReview` disconnected; UI POSTs broken 415; CLI `model list` bug) | Good (deterministic fallback on failure/drift) | Low-Mod (sync HTTP train; SQL JSON artifacts) | Moderate (`AnomalyDetector` missing runtime SHA-256 check; heavy endpoints unthrottled) | High (`ShadowPredictionRecord`, `ModelDriftReport`, `ModelPromotionEvent`) | High (rollback + quarantine + fallback) | **Lab-only** (unvalidated on real apps) | High | Moderate | **Prototype-ready / Development-ready** (NOT Production-ready until trained/validated on real telemetry & UI/serializer fixed) |
| **Noir-Diagnose, Noir-Plan (ML), Noir-Learn** | Absent | Absent | N/A | N/A | N/A | N/A | N/A | Absent | N/A | N/A | **Not Implemented (`L0`)** |
| **Platform Auth, RBAC, Frontend & CI/CD** | Moderate | Partial (CI skips 7 apps; Selenium broken/stale) | Good (`/health/?deep=1`, ECS/AppRunner) | Good | **Needs P0 fixes** (`CompanyProfileSerializer.status`, `RegisterView` email takeover, mock fallbacks) | Moderate (`RequestTimingMiddleware`) | Good | N/A | Moderate | Moderate | **Development-ready** (blocked from Production sign-off by `V01`, `V03`, `W29`) |

---

## Section 18 — Prioritized Remaining Development Roadmap

### P0 — Correctness, Safety & Blocking Integration Defects

1. **Fix RBAC Self-Approval & OAuth Account Takeover Vulnerabilities (`V01`, `V03`)**
   - *Current State:* `CompanyProfileSerializer` allows patching `status='approved'`; `RegisterView.post` sets password on existing OAuth emails without verification.
   - *Required Implementation:* Add `'status'` to `CompanyProfileSerializer.Meta.read_only_fields`; reject `RegisterView.post` with `400` if `User` with email already exists; fix unimported `Response` in `accounts/services/github.py`.
   - *Dependencies:* None.
   - *Acceptance Criteria:* Pending company receives `400`/ignored `status` on `PATCH /company/me/`; duplicate email registration returns `400`.
   - *Required Tests:* Negative RBAC & account-takeover tests in `accounts/tests.py`.
   - *Expected Benefit:* Eliminates two critical privilege-escalation/account-takeover security bugs.

2. **Fix Broken Frontend `Content-Type` Headers & Mock Fallbacks (`T09`, `T17`, `T18`, `T21`, `T24`, `T26`, `T27`, `E21`, `M27`)**
   - *Current State:* `AnomalyWorkspace`, `ModelRegistryWorkspace`, and `NoirLabWorkspace` POSTs fail with DRF HTTP `415`; `apiFetch` doesn't refresh expired tokens; legacy pages inject hardcoded mock data on errors.
   - *Required Implementation:* Default `'Content-Type': 'application/json'` in `apiFetch` when `body` is string (or add headers in the 3 workspaces); add 401 refresh-and-retry in `apiFetch`; remove `DEMO_*`/`fallbackUsers`/synthetic project fallbacks and `8.15` display constants.
   - *Dependencies:* None.
   - *Acceptance Criteria:* All UI buttons in Lab, Model Registry, and Anomaly workspaces succeed (`200`/`201`) in browser; API failures render honest error alerts.
   - *Required Tests:* Vitest + mocked `fetch` tests verifying headers and error states (`W18`).
   - *Expected Benefit:* Restores interactive usability of Phases 10–14 in the web UI.

3. **Fix CI Blind Spot (`W29`, `U16`)**
   - *Current State:* `.github/workflows/verify.yml:22` runs `manage.py test apps.projects` only, skipping 7 Django apps.
   - *Required Implementation:* Update `verify.yml` to run `python manage.py test apps` and add `npm test` once frontend tests exist.
   - *Dependencies:* None.
   - *Acceptance Criteria:* PR CI executes all 164+ backend tests.
   - *Required Tests:* CI workflow run on PR.
   - *Expected Benefit:* Prevents regressions in `intelligence`, `campaigns`, `ml_models`, `telemetry`, `lab`, `accounts`, and `users`.

4. **Fix CLI Integration Bugs & Stale Binary (`S02`, `S11`, `S15`, `S28`, `S31`, `M25`)**
   - *Current State:* `noir model list` shares `capability` var; `noir test`/`run` omit `status`; `cli/noir` binary lacks `lab breakpoint`; `noir fault inject` hides `400 daemon_inactive`.
   - *Required Implementation:* Isolate `listCapability` in `ml_commands.go`; pass explicit `status` in `test.go` & `run.go`; warn or pass `allow_offline` in `fault.go`; rebuild `cli/noir` & `~/.local/bin/noir`.
   - *Dependencies:* None.
   - *Acceptance Criteria:* `noir model list` returns both `Noir-Predict` and `Noir-Detect`; failed `noir test` saves `status='failed'`; `noir lab breakpoint --help` works from compiled binary.
   - *Required Tests:* Go unit tests for `model list`, `lab breakpoint`, `test.go`, `recommend.go`.
   - *Expected Benefit:* Aligns CLI behavior with backend contracts.

### P1 — Finish Existing Partially Implemented Capabilities

5. **Expose `execution_mode`, `adaptive_policy`, and `pinned_model` in Campaign Creation & Reporting (`C01`, `C10`, `C14`, `L01`, `L21`, `S06`, `T12`, `T14`)**
   - *Current State:* `CampaignCreateSerializer` drops `execution_mode` and omits `adaptive_policy`/`pinned_model`; `campaigns/reporting.py:122-123` hardcodes `ml_model_available=False`.
   - *Required Implementation:* Add optional `execution_mode`, `adaptive_policy_id`, `pinned_model_id` (validated per project) to `CampaignCreateSerializer`, `CampaignWorkspace.tsx`, and `campaigns/reporting.py`.
   - *Dependencies:* P0 CI & UI fixes.
   - *Acceptance Criteria:* `noir campaign create --mode ML_ADAPTIVE` and UI campaign creation attach policies and run `AdaptiveDecisionArbiter` end-to-end.
   - *Required Tests:* `campaigns/tests.py` E2E `ML_ADAPTIVE` test + `campaign_test.go`.
   - *Expected Benefit:* Unlocks Phase 11–14 ML/statistical adaptive execution for actual users.

6. **Unify `DeterministicExecutionController` (`noir regression --ai-loop`) with `ml_models` & Telemetry (`B02`, `B19`, `C01`, `C14`, `D15`, `N19`, `Q06`)**
   - *Current State:* `intelligence/controller.py` uses `DeterministicUnavailableProvider` and empty `TelemetrySnapshot()`; `coordinator.py:861-869` omits `attempt_number`, `timeout_count`, `throughput_rps`; `ShadowPredictionRecord.observed_outcome` isn't auto-backfilled.
   - *Required Implementation:* Register `NoirPredictPredictor` adapter in `intelligence/interfaces.py`, extract shared `build_inference_features()` used by Lab/Campaigns/Controller, and backfill prior `ShadowPredictionRecord.observed_outcome` on attempt completion.
   - *Dependencies:* P1 #5.
   - *Acceptance Criteria:* `LoopReview` and `Coordinator` receive identical feature schemas; `ShadowPredictionRecord` populates `observed_outcome` automatically for drift Brier monitoring.
   - *Required Tests:* `intelligence/tests.py` + `ml_models/tests.py` feature parity and backfill tests.
   - *Expected Benefit:* Eliminates training-serving skew and unifies Phase 7 and Phase 13 loops.

7. **Fix `NoirDetectTrainer` Evaluation, Artifact Integrity, & Quality Gates (`D17`, `D19`, `D25`, `E12`, `E14`, `E16`, `O07`, `O15`, `O16`, `P16`, `P26`, `V21`)**
   - *Current State:* `NoirDetectTrainer` copies `cal_metrics` into `test_metrics` without scoring `test_recs`; lacks `precision`/`FNR`; `AnomalyDetector` skips SHA-256 verification; `NoirPredict` permits `+0.02` Brier slack; `compare` ignores `Noir-Detect`.
   - *Required Implementation:* Score `test_recs` in `NoirDetectTrainer`, compute `precision`/`F1`/`FNR`, call `verify_artifact_integrity` in `AnomalyDetector.assess`, tighten `NoirPredict` validation gate (beat baselines + min test positives + non-collapsed calibrator), and add `Noir-Detect` branch to `compare_champion_vs_challenger`.
   - *Dependencies:* None.
   - *Acceptance Criteria:* `Noir-Detect` reports independent `test_metrics`; tampered `Noir-Detect` artifacts are rejected at inference.
   - *Required Tests:* `ml_models/tests.py` assertions for independent test split, `precision`/`FNR`, and `Noir-Detect` tamper rejection.
   - *Expected Benefit:* Ensures sound statistical validation and security parity across both ML models.

8. **Sandbox Host `pytest` Execution & Complete Regression Lifecycle (`A11`, `A17`, `A20`, `A21`, `V05`, `V08`, `V25`)**
   - *Current State:* `noir regression` / `noir campaign run` execute pytest unsandboxed on host; drafts cannot be rejected/regenerated; `TestRun.logs`/`FaultInjectionLog` bypass `redact_sensitive()`; heavy train/lab endpoints allow `1200/min`.
   - *Required Implementation:* Add containerized `--sandbox` pytest runner in CLI; add draft `status` + reject/regenerate endpoint; apply `redact_sensitive()` to `TestRun`/`FaultInjectionLog`; add `10/min` `ScopedRateThrottle` on `/train/`, `/lab/campaigns/`, `/lab/breakpoint/`.
   - *Dependencies:* Docker Engine.
   - *Acceptance Criteria:* Regression pytest executes inside ephemeral container with restricted network/FS when sandboxed; heavy endpoints throttle bursts.
   - *Required Tests:* `test_regression_drafts.py` reject/regenerate tests; throttle tests.
   - *Expected Benefit:* Hardens security and lifecycle completeness.

### P2 — Complete Model Validation & Real-World Integration

9. **Enable Training & Evaluation on Real-World Telemetry (`D01`, `D20`, `M22`, `N27`, `N28`, `O01`, `U01`, `U24`, `W27`)**
   - *Current State:* `ModelTrainView` only trains on synthetic `LabDatasetVersion`; `TelemetryDatasetExport` is unused by ML trainers.
   - *Required Implementation:* Build `TelemetryDatasetBuilder` converting real `ExecutionTelemetrySummary` + `TestRun`/`ExecutionAttempt` sequences (filtering out `lab-local` by default) into leakage-checked train/val/cal/test splits, plus retry & commit-change features (`D06`, `D09`) and `docker stats` target telemetry (`N05`).
   - *Dependencies:* P1 #6, #7.
   - *Acceptance Criteria:* Train and validate `Noir-Predict` and `Noir-Detect` on real multi-project CI telemetry; measure sim-to-real transfer metrics.
   - *Required Tests:* Integration tests in `ml_models/tests.py` & `telemetry/tests.py` + real-app benchmark (`W24`–`W27`).
   - *Expected Benefit:* Transitions Noir ML from Lab-only proof-of-concept to real-world reliability telemetry.

10. **Port `Noir-Explore` Breakpoint Discovery to Real Containers & Traffic Windows (`J31`, `J33`, `J34`, `J35`, `K16`, `K17`, `T15`, `T16`)**
    - *Current State:* `breakpoint_campaign.py` probes in-process Python math only; no UI panel exists.
    - *Required Implementation:* Add `NoirLabWorkspace.tsx` Breakpoint tab + Recharts visualization; build real-target adapter driving `cli/internal/faults` (`tc netem` + `stress-ng` + HTTP traffic windows with `p95` gating).
    - *Dependencies:* P0 #2, #4.
    - *Acceptance Criteria:* Breakpoint campaign finds real container `p95` latency boundary with single-fault attribution controls.
    - *Required Tests:* Non-destructive test against `noir-lab/docker-compose.yml` containers (`8091`/`8092`).
    - *Expected Benefit:* Delivers real-world combined-fault breakpoint discovery.

11. **Complete Frontend Observability & Governance Dashboards (`P21`, `P22`, `Q13`, `T22`, `T23`, `T24`)**
    - *Current State:* `ModelRegistryWorkspace.tsx` lacks Drift Monitoring, Challenger Comparison, Rollback, and Audit Trail panels.
    - *Required Implementation:* Wire `POST .../monitor/`, `POST .../compare/`, `POST .../rollback/`, `ModelDriftReport` PSI charts, and `ModelPromotionEvent` timeline into `ModelRegistryWorkspace.tsx`.
    - *Dependencies:* P0 #2, P1 #7.
    - *Acceptance Criteria:* Operators can monitor drift, compare challengers, approve, deploy, quarantine, and rollback completely from UI.
    - *Required Tests:* Vitest component tests + Playwright/Selenium E2E (`W18`, `W19`).
    - *Expected Benefit:* Full MLOps governance parity between CLI and web UI.

### P3 — Implement Missing Intelligence Capabilities

12. **Implement `Noir-Diagnose` Multi-Class Failure Classifier (`F01`–`F19`, `L23`, `W06`)**
    - *Current State:* Only string constant + rule-based `RootCauseIndicator` on `FaultInjection`.
    - *Required Implementation:* Build `diagnose_pipeline.py` training a calibrated multi-class classifier on `LabDatasetVersion` `failure_class` + real OTel/log/metric features, returning ranked causes, confidence/uncertainty, and `DiagnosticFeedback` human confirmation.
    - *Dependencies:* P2 #9.
    - *Acceptance Criteria:* Beats rule-based `RootCauseIndicator` on held-out `failure_class` splits and integrates into `CampaignReport` & `TestDraftView`.
    - *Required Tests:* `Noir-Diagnose` unit, calibration, and ranking tests (`W06`).
    - *Expected Benefit:* Automates probabilistic failure triage and root-cause isolation.

13. **Implement `Noir-Plan` Intelligent Experiment Planner (`G01`–`G18`, `L24`, `H08`, `H12`, `U17`, `U18`)**
    - *Current State:* Only stateless coverage-gap recommendations (`templates.py`) and glob PR mapping (`pr_selection.py`).
    - *Required Implementation:* Build cost- and risk-aware `Noir-Plan` prioritizing high-risk fault/service pairs from topology + `Noir-Predict`; add `noir recommend --run`, headless CI `NOIR_TOKEN` auth, and GitHub Action PR integration.
    - *Dependencies:* P1 #6, P2 #9.
    - *Acceptance Criteria:* CI PR workflow automatically runs `noir recommend --run` and tracks failure-discovery efficiency (`W26`).
    - *Required Tests:* Planning & selection efficiency benchmarks (`W07`, `W26`).
    - *Expected Benefit:* Closes the loop on risk-driven CI test selection and automated fault planning.

### P4 — Production Hardening, Continuous Learning & Advanced Autonomy

14. **Implement `Noir-Learn` Continuous Learning & Async Job Queue (`O22`, `Q14`, `Q15`, `Q18`–`Q25`, `L18`, `L26`)**
    - *Current State:* Synchronous HTTP training/Lab runs; manual monitoring; no automated dataset refresh or drift-triggered challenger retraining.
    - *Required Implementation:* Add background task worker (`TrainingJob` + async Lab sweeps), automated post-campaign drift checks + critical drift notifications, scheduled/drift-triggered candidate challenger training (strictly gated by champion comparison + human approval before `ACTIVE`), and optional post-failure regression draft proposals.
    - *Dependencies:* P1–P3 complete.
    - *Acceptance Criteria:* System detects live drift, builds refreshed dataset, trains challenger, verifies beat-champion gate, and notifies human reviewer without auto-modifying production execution.
    - *Required Tests:* End-to-end closed-loop continuous-learning integration tests.
    - *Expected Benefit:* Achieves full autonomous reliability engineering with human-governed safety.

---

## Section 19 — Additional Discovered Capabilities

### X001 — Lynx static architecture & tech-stack intelligence profiler

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Pure-Go weighted file-evidence & dependency-keyword profiler (`cli/internal/lynx/`) classifying primary/secondary languages, frameworks, libraries, runtimes, tools, and architectures (`monolith`, `microservices`, `cli`, etc.) synced via `noir sync`/`scan`/`analyze`.

Evidence:
- cli/internal/lynx/collector.go:1-195
- cli/internal/lynx/data.go:1-365
- cli/internal/lynx/identify.go:1-70
- cli/internal/lynx/profiler.go:1-200
- cli/internal/lynx/scoring.go:1-165
- cli/internal/lynx/profiler_test.go (3 tests)

Execution flow:
Walks repository ignoring vendor/build dirs, matches weighted evidence tokens, scores stacks, and posts profile to `/api/project/{code}/profile/`.

Runtime verification:
Passed in `make -C cli test` (`profiler_test.go`: 3/3).

Limitations:
Heuristic keyword matching only (no full AST parsing).

Missing components:
Import-graph dependency extraction for `H08`.

Dependencies:
Go stdlib.

Recommended next action:
Extend Lynx to emit service dependency edges for `Noir-Plan` and `H08`.

### X002 — Cross-experiment collective chaos synthesis & outlier detection

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Deterministic rule-based intelligence

Description:
`CollectiveReportAggregator` (`projects/chaos_reporting.py:898-1163`) aggregates multiple completed `FaultInjection` reports across a project, computes statistical resilience score distribution, detects per-run anomalies/outliers, identifies recurring failure patterns (`restart_conn_drops`, `latency_surge`, `rto_exceeded`, `http_5xx`), and synthesizes a deduplicated remediation roadmap.

Evidence:
- backend/apps/projects/chaos_reporting.py:898-1163 (`CollectiveReportAggregator`)
- GET `/api/projects/<id>/chaos/collective-report/`
- frontend/src/pages/ChaosCollectiveReportPage.tsx:1-776
- backend/apps/projects/test_report_engine.py

Execution flow:
Aggregates completed faults on demand and returns collective score, grade, matrix, outliers, and prioritized roadmap.

Runtime verification:
Passed in `test_report_engine.py` (`manage.py test apps`).

Limitations:
Limited to `FaultInjection` experiments; does not merge `TestingCampaign` or `LabBreakpoint` runs.

Missing components:
Include `TestingCampaign` and `AnomalyEvent` summaries in collective resilience score.

Dependencies:
`FaultInjection`, `chaos_reporting.py`.

Recommended next action:
Integrate `TestingCampaign` reliability metrics into `CollectiveReportAggregator`.

### X003 — Sample-gated statistical measurement & RTO boundary engine

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Statistical prediction

Description:
Dual-verified Go (`cli/internal/faults/experiment.go`) and Python (`projects/chaos_reporting.py`) measurement engine enforcing `MIN_P95=10`, `MIN_P99=20`, `MIN_STDDEV=5`, 3-sigma anomaly detection, null-preservation (never fabricating `0.0`), and consecutive healthy probe confirmation streaks for Recovery Time Objective (RTO).

Evidence:
- cli/internal/faults/experiment.go:470-680
- backend/apps/projects/chaos_reporting.py:13-189
- backend/apps/projects/test_measurement_engine.py (23 tests)
- backend/apps/projects/test_measurement_invariants.py (12 tests)

Execution flow:
Recomputes metrics strictly from raw observations with sample-count gates before grading.

Runtime verification:
Passed `35` measurement tests in `manage.py test apps` and `3` tests in `make -C cli test`.

Limitations:
None in core statistical gating.

Missing components:
None.

Dependencies:
`cli/internal/faults`, `chaos_reporting.py`.

Recommended next action:
Reuse these exact sample gates in `Noir-Explore` traffic windows.

### X004 — Time-uniform alpha-spending binomial safety bound (`STATISTICAL_ADAPTIVE`)

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Statistical prediction

Description:
`evaluate_statistical_evidence()` (`ml_models/statistical_evidence.py:34-114`) computes a sequential time-uniform confidence bound `p_upper = 1 - ((1 - confidence_level)/max_attempts)^(1/k)` allowing early stopping without requiring an ML model when consecutive passes satisfy `max_acceptable_failure_risk`.

Evidence:
- backend/apps/ml_models/statistical_evidence.py:1-114
- backend/apps/ml_models/adaptive_engine.py:72-91

Execution flow:
Evaluates cumulative alpha-spending bound per attempt and checks remaining-budget risk.

Runtime verification:
Passed in `ml_models/tests.py` (`48.75%` savings in test; `37.19%` in `dev.sqlite3` DS2).

Limitations:
Assumes independent attempts (`attempts_independent=True`).

Missing components:
Expose in `noir regression --adaptive` as a bridge before full ML readiness.

Dependencies:
`math`, `AdaptivePolicy`.

Recommended next action:
Allow `STATISTICAL_ADAPTIVE` selection via `CampaignCreateSerializer`.

### X005 — Beta-Binomial & Rule-Based predictive baselines (`ml_models/baselines.py`)

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Statistical prediction

Description:
Implements 4 standalone non-ML baselines (`ConstantProbabilityBaseline`, `HistoricalFrequencyBaseline`, `RuleBasedBaseline`, `BetaBinomialStatisticalBaseline`) with full binary classification + Expected Calibration Error (`compute_ece`) evaluation.

Evidence:
- backend/apps/ml_models/baselines.py:1-164

Execution flow:
Evaluated automatically alongside every `Noir-Predict` training run.

Runtime verification:
Passed in `ml_models/tests.py` and persisted in `dev.sqlite3`.

Limitations:
Not exposed as standalone fallback predictors when `Noir-Predict` fails validation (only deterministic `CONTINUE` fallback is used).

Missing components:
Optional fallback option using `BetaBinomialStatisticalBaseline`.

Dependencies:
`numpy`, `scikit-learn.metrics`.

Recommended next action:
Keep all 4 baselines as mandatory validation benchmarks.

### X006 — Unseen-variant zero-shot generalization evaluator

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Classical machine learning

Description:
`LabDatasetBuilder` + `NoirPredictTrainer` support holding out an entire `unseen_variant` (`--unseen-variant`) completely absent from `train`/`validation`/`calibration`/`test` to measure out-of-distribution generalization across application architectures.

Evidence:
- backend/apps/lab/dataset_builder.py:79-118
- backend/apps/ml_models/predict_pipeline.py:259-263
- cli/cmd/lab.go:130 (`--unseen-variant`)

Execution flow:
Evaluates `Noir-Predict` on `unseen_variant` and persists `unseen_variant_metrics`.

Runtime verification:
Passed in `ml_models/tests.py` (`unseen_brier=0.004051`) and verified in `dev.sqlite3` (`RegisteredModel #6`: `unseen_brier=0.001056`).

Limitations:
Not evaluated for `Noir-Detect`.

Missing components:
Add `unseen_variant` evaluation to `NoirDetectTrainer` too.

Dependencies:
`LabDatasetBuilder`, `NoirPredictTrainer`.

Recommended next action:
Mandate an `unseen_variant` holdout check in model promotion criteria.

### X007 — Pure-NumPy sklearn-free JSON IsolationForest & Platt inference engine

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Classical machine learning

Description:
`ml_models/artifacts.py` + `calibration.py` + `predict_pipeline.py` serialize trained `LogisticRegression` and `IsolationForest` trees into canonical SHA-256-verified JSON and execute tree path-length & logit scoring in pure NumPy without `pickle`/`joblib` or sklearn runtime model objects.

Evidence:
- backend/apps/ml_models/artifacts.py:1-85
- backend/apps/ml_models/tests.py:94-106 (`test_isolation_forest_json_serialization_matches_sklearn`)

Execution flow:
Eliminates pickle RCE vulnerabilities and sklearn version-drift serialization breakage.

Runtime verification:
Passed in `ml_models/tests.py` (exact floating-point parity with `sklearn.IsolationForest.score_samples`).

Limitations:
None.

Missing components:
None.

Dependencies:
`numpy`, `hashlib`.

Recommended next action:
Keep pure-JSON + SHA-256 inference architecture.

### X008 — Deterministic local requirement behavior decomposition (`requirements.py` + `templates.py`)

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Deterministic rule-based intelligence

Description:
Decomposes structured or template-matched acceptance requirements (`retry_policy`, `timeout_fallback`, `outcome_display`, `error_rejection`, `recovery_health`) into verifiable clauses, clarifying questions, and optimistic-locked behavior revisions without external LLMs.

Evidence:
- backend/apps/projects/requirements.py:1-140
- backend/apps/intelligence/templates.py:59-104,169-273
- frontend/src/components/RequirementsWorkspace.tsx:1-155

Execution flow:
Splits requirement clauses, generates clarifying questions, and chains into `RegressionTestDraft`s.

Runtime verification:
Passed in `test_requirements.py` (`manage.py test apps`).

Limitations:
Bounded to 5 deterministic keyword templates unless user supplies explicit `behaviors`.

Missing components:
Broader deterministic patterns or optional local SLM parser.

Dependencies:
`TestRequirement`, `templates.py`.

Recommended next action:
Expand supported behavioral requirement templates based on user requirements.

### X009 — JUnit XML security-hardened case-history & series/attempt deduplication

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L4
Intelligence type: Conventional software automation

Description:
`case_history.py` parses JUnit XML with XXE/entity-expansion blocking (`<!DOCTYPE`, `<!ENTITY`, `\x00`, `<=1MB`, `<=5000` cases), report SHA-256 conflict detection (`409`), `<rerun>`/`<flaky>` rejection, and `(project, commit, environment, series, attempt)` uniqueness.

Evidence:
- backend/apps/projects/case_history.py:29-147
- backend/apps/projects/test_case_history.py

Execution flow:
Ingests clean CI test histories safely for flaky detection and PR selection evaluation.

Runtime verification:
Passed in `test_case_history.py`.

Limitations:
Not invoked automatically by `noir test` or `noir campaign run`.

Missing components:
Auto-upload JUnit XML from `noir campaign run` / `noir test`.

Dependencies:
`xml.etree.ElementTree`, `TestCaseResult`.

Recommended next action:
Auto-populate `TestCaseResult` on `noir campaign run` completion.

### X010 — Context-aware telemetry baseline comparison (`TelemetryBaseline` & `BaselineComparison`)

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Statistical prediction

Description:
`apps/telemetry/pipeline.py:424-540` maintains versioned `TelemetryBaseline`s keyed by `(project, test_id, environment, commit_sha)` and creates `BaselineComparison` records checking environment/commit compatibility before computing deltas.

Evidence:
- backend/apps/telemetry/models.py:152-185
- backend/apps/telemetry/pipeline.py:424-540
- backend/apps/telemetry/tests.py

Execution flow:
Prevents misleading baseline comparisons across mismatched commits or environments.

Runtime verification:
Passed in `telemetry/tests.py` (`dev.sqlite3` contains 1 `TelemetryBaseline` and 6 `BaselineComparison` rows).

Limitations:
Not rendered in `TelemetryWorkspace.tsx`.

Missing components:
Baseline delta visualization in `TelemetryWorkspace.tsx`.

Dependencies:
`TelemetryBaseline`, `BaselineComparison`.

Recommended next action:
Display `BaselineComparison` results inside `TelemetryWorkspace.tsx`.

### X011 — Automated Docker container & Compose topology discovery (`docker_detector.go`)

Implementation status: PRESENT
Verification status: STATIC_VERIFIED
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`cli/internal/detector/docker_detector.go` parses `docker-compose.yml`/`compose.yaml` and `Dockerfile*`, queries `docker ps -a`, and correlates project services with running containers for `noir sync`, `noir scan`, and `noir fault`.

Evidence:
- cli/internal/detector/docker_detector.go:1-395

Execution flow:
Maps local project services to Docker container names/ports.

Runtime verification:
Static-verified in Go source; no dedicated `docker_detector_test.go`.

Limitations:
No unit tests in `cli/internal/detector/` for `docker_detector.go`.

Missing components:
Add `docker_detector_test.go` testing Compose YAML parsing and container matching.

Dependencies:
`gopkg.in/yaml.v3`, `docker ps`.

Recommended next action:
Add unit tests for `docker_detector.go`.

### X012 — Bounded thread-safe telemetry ring buffer (`cli/internal/telemetry.BoundedBuffer`)

Implementation status: PRESENT
Verification status: VERIFIED_TESTS
Maturity level: L3
Intelligence type: Conventional software automation

Description:
`BoundedBuffer` (`cli/internal/telemetry/collector.go:110-215`) buffers telemetry batches safely under a mutex with fixed `MaxItems`, drop counter, and error-preserving `Flush()` retry semantics.

Evidence:
- cli/internal/telemetry/collector.go:110-215
- cli/internal/telemetry/collector_test.go (2 tests)

Execution flow:
Prevents memory exhaustion if backend telemetry ingest is temporarily unreachable.

Runtime verification:
Passed in `make -C cli test` (`TestBoundedBufferCapacityAndFlush`).

Limitations:
Used in `collector_test.go`; `noir regression` & `noir campaign run` currently call `SendRequest` once inline rather than buffering across attempts.

Missing components:
Wire `BoundedBuffer` across campaign/fault daemon loops.

Dependencies:
Go `sync.Mutex`.

Recommended next action:
Use `BoundedBuffer` inside `noir fault listen` and `noir campaign run`.


---

## Section 20 — Final Verdict

1. **What intelligent capabilities does Noir actually possess today?**
   Noir possesses deterministic template-based regression test drafting & requirement decomposition (`apps/intelligence`, `apps/projects`), a statistical/rule-based chaos reporting & collective synthesis engine (`chaos_reporting.py`), JUnit flaky-test & PR glob-based test selection (`case_history.py`, `pr_selection.py`), a lease-fenced campaign orchestration engine (`apps/campaigns`), a genuine local `scikit-learn` failure predictor (`Noir-Predict`) and anomaly detector (`Noir-Detect`) with an MLOps registry, drift monitor, and adaptive policy simulator (`apps/ml_models`), an isolated Lab training/dataset environment (`apps/lab`, `noir-lab/`), and a 1D numerical breakpoint finder (`noir-lab/breakpoint_campaign.py`).

2. **Which features are completely functional?**
   `NoirPolicyEngine` deterministic pilot loop (`noir regression`), regression draft editing/preview/SHA-256 approval, JUnit flaky detection, PR test selection API, chaos statistical reporting & collective synthesis, `TestingCampaign` fixed-budget lifecycle & lease reconciliation, `LabExperimentRunner` + `LabDatasetBuilder`, `Noir-Predict` & `Noir-Detect` backend APIs + CLI training/deployment/monitoring (excluding `noir model list` default filter bug), `AdaptivePolicySimulator`, and standalone `noir-lab/breakpoint_campaign.py`.

3. **Which features are genuinely powered by machine learning?**
   Only two models: **`Noir-Predict`** (`sklearn.linear_model.LogisticRegression` + 1D `PlattCalibrator`) and **`Noir-Detect`** (`sklearn.ensemble.IsolationForest`), both persisted as SHA-256-verified JSON artifacts and evaluated on CPU via NumPy.

4. **Which features are LLM-dependent?**
   **None.** Zero features require or invoke OpenAI, Gemini, Anthropic, Groq, Ollama, or any LLM.

5. **Which features are numerical or rule-based?**
   - *Numerical search:* `noir-lab/breakpoint_campaign.py` (1D secant linear interpolation + midpoint binary search).
   - *Statistical (non-ML):* `evaluate_statistical_evidence` (alpha-spending binomial bound), `AnomalyBaseline` (MAD/IQR), `drift.py` (PSI/KS), `baselines.py` (constant/frequency/Beta-Binomial), `MetricsAggregator` (sample-gated P95/P99 & 3-sigma).
   - *Deterministic rule-based:* `FAULT_TEMPLATES`, `SUPPORTED_REQUIREMENT_TEMPLATES`, `NoirPolicyEngine`, `ChaosReporting` (`FindingDetector`, `HypothesisEvaluator`, `RootCauseIndicator`, `RecommendationEngine`), `recommend_chaos_experiments`, `PullRequestTestSelection`, `FlakyCandidates`, and `Lynx`.

6. **Which models have actually been trained?**
   In `backend/dev.sqlite3`, 8 model versions have been trained on Noir Lab datasets: 3 `Noir-Predict` models (`v1` & `v2` failed validation on DS2; `v3` trained on DS3) and 5 `Noir-Detect` models (`v1`–`v5`). `Noir-Diagnose`, `Noir-Plan`, and `Noir-Learn` have never been trained because they do not exist.

7. **Which models have passed validation?**
   In `dev.sqlite3`: `Noir-Predict` `id=6` (`dormcare-predict:v3` on DS3) passed validation (`brier=0.000412`, `roc_auc=1.0`, `unseen_brier=0.001056`), while `id=1,2` (`v1, v2` on DS2) failed (`VALIDATION_FAILED`). For `Noir-Detect`: `id=3` (`v1`), `id=4` (`v2`), `id=7` (`v4`), and `id=8` (`v5`) passed calibration validation (`id=5` `v3` failed with `0.0` recall before the zero-variance fix and was quarantined). Note: `Noir-Detect` validation currently checks calibration metrics rather than an untouched `test` partition.

8. **Which models are currently deployed?**
   In `dev.sqlite3`, two `ACTIVE` champions (`is_champion=1`) are deployed: **`RegisteredModel #6` (`dormcare-predict:v3`)** for `Noir-Predict`, and **`RegisteredModel #8` (`dormcare-detect:v5`)** for `Noir-Detect`. (Note that `ModelDriftReport #4` flagged critical drift `max_psi=7.877285` on Model #6, which remained `ACTIVE` because `auto_quarantine` was not enabled.)

9. **Which deployed models are connected to live inference?**
   Both `Noir-Predict` (`#6`) and `Noir-Detect` (`#8`) are connected to live inference inside `POST /ml/models/predict/`, `POST /ml/anomalies/`, and `CampaignOrchestrator.submit_attempt_result` (`TestingCampaign`), **but** `Noir-Predict` is **disconnected** from `LoopReview` (`noir regression --ai-loop`) and unreachable in new user-created campaigns because `CampaignCreateSerializer` omits `execution_mode`, `adaptive_policy`, and `pinned_model`.

10. **Which features exist only in Noir Lab?**
    All ML training (`Noir-Predict`, `Noir-Detect`), `AdaptivePolicySimulator`, 1D breakpoint discovery (`Noir-Explore` / `breakpoint_campaign.py`), combined `network_delay + workers` fault attribution (`requires_combination_in_trials`), database/cache unavailability fault scenarios, and ground-truth `failure_class` dataset labeling exist **only** in Noir Lab.

11. **Which features operate on real applications?**
    `noir scan`/`sync`/`analyze` (`Lynx` + Docker discovery), `noir run`, `noir fault inject`/`listen` (`tc netem`, `stress-ng`, container stop/restart, HTTP steady-state probing, chaos reporting), `noir regression` + draft/approval templates, JUnit case-history flaky detection, `noir recommend` PR test selection, `TestingCampaign` pytest execution, `TelemetryIngestionPipeline` / OTel normalization, and `AnomalyDetector` campaign runtime checks (using Lab-trained models).

12. **Can Noir generate and verify regression tests?**
    **Partially.** It can deterministically draft regression tests from failed fault criteria (6 fault templates) or requirements (5 keyword templates or structured manual inputs), allow editing, render a SHA-256-locked `pytest` assertion wrapper (`request.getfixturevalue(fixture)[field] == expected`), and execute/verify it via `noir regression` or `TestingCampaign`. It cannot generate arbitrary multi-step test code via AI, reject/regenerate drafts, or auto-verify tests upon approval.

13. **Can Noir predict failures?**
    **Partially (Lab-validated only).** `Noir-Predict` (`LogisticRegression` + Platt calibration) predicts `next_attempt_failure` probabilities via API and inside `TestingCampaign` when an `adaptive_policy` is attached in DB, but is trained strictly on synthetic Noir Lab data, omitted from `CampaignCreateSerializer`, and disconnected from `noir regression --ai-loop`.

14. **Can Noir detect anomalies?**
    **Partially.** `Noir-Detect` (`IsolationForest` + MAD/IQR contextual baselines) scores 6 runtime metrics, suppresses expected fault effects, persists `AnomalyEvent`s, and vetoes `ML_ADAPTIVE` early stopping in campaigns. However, it is trained on Lab data, lacks independent test-split evaluation and `precision`/`FNR` metrics, omits `verify_artifact_integrity` at inference, isn't wired into `noir regression`/`FaultInjection`, and its frontend action buttons fail with HTTP `415`.

15. **Can Noir diagnose failures?**
    **Partially (deterministic rules only; no ML).** `RootCauseIndicator` in `chaos_reporting.py` infers rule-based root causes for `FaultInjection` reports, and `build_failure_group_summary` counts JUnit failure messages (explicitly disclaiming diagnosis). `Noir-Diagnose` does not exist.

16. **Can Noir intelligently plan experiments?**
    **Partially (deterministic heuristics & 1D Lab search only; no ML).** `ExperimentRecommendationsView` recommends untested/failed chaos fault types via fixed priority rules, and `breakpoint_campaign.py` plans 1D delay grids via linear interpolation in Noir Lab. `Noir-Plan` ML planning does not exist.

17. **Can Noir discover breaking points?**
    **Yes inside Noir Lab; No on real applications.** `noir-lab/breakpoint_campaign.py` and `POST /api/project/<id>/lab/breakpoint/` discover adjacent `10 ms` passing/failing latency boundaries (`130`/`140 ms`) on the simulated in-process `shop_service` DB dependency. It does not run against real deployed applications, real infra metrics, or traffic windows, has no frontend UI, and is missing from the prebuilt `cli/noir` binary.

18. **Can Noir identify combined fault interactions?**
    **Only inside `noir-lab/breakpoint_campaign.py`.** It pairs simulated `network_delay` with fixed simulated CPU `workers` and isolates `requires_combination_in_trials` via CPU-only and delay-only controls. Real Docker faults, `TestingCampaign` safety policies, and `LabApplicationState.apply_fault` all restrict targets to a single active fault.

19. **Can Noir conduct autonomous reliability campaigns?**
    **Partially.** `TestingCampaign` (`apps/campaigns`) autonomously dispatches pre-approved pytest items to polling CLI runners with atomic budgets, safety policies, lease recovery, anomaly checks, and adaptive early stopping (`STOP_SUFFICIENT_EVIDENCE`). However, it does not autonomously plan experiments, inject faults during `campaign run`, diagnose failures, generate new regression drafts, or run end-to-end `Inject -> Observe -> Analyze -> Generate -> Verify -> Repeat`.

20. **Can Noir learn continuously from new experiments?**
    **No.** `Noir-Learn` does not exist. There is no automated dataset refresh, no scheduled or drift-triggered retraining, no auto-backfill of `ShadowPredictionRecord.observed_outcome`, and no human-feedback loop from `AnomalyEvent` dismissals into model updates.

21. **Can Noir function without external AI services?**
    **Yes — 100%.** Noir has zero external AI SDKs or API calls and runs completely offline from external AI providers (with deterministic templates handling constrained NL/fault cases).

22. **Which components are genuinely production-ready?**
    Individually, the **Chaos Measurement & Reporting Engine** (`chaos_reporting.py`, `cli/internal/faults/experiment.go`), **Campaign Orchestration State Machine** (`apps/campaigns` excluding serializer/reporting gaps), **Telemetry Ingestion & Leakage-Checked Lab Dataset Builders** (`apps/telemetry`, `apps/lab/dataset_builder.py`), and **Pure-JSON Artifact Registry & Safety Policy Core** (`ml_models/registry.py`, `intelligence/policies.py`) show production-grade engineering patterns. **Platform-wide, Noir is NOT yet production-ready** due to P0 auth/RBAC defects (`V01`, `V03`), broken frontend ML/Lab POST headers (`T09`/`T17`/`T18`/`T21`), CI skipping 7 of 8 Django apps (`W29`), unsandboxed host `pytest` execution (`A21`/`V08`), and Lab-only ML validation (`U01`/`U24`).

23. **What is preventing Noir from becoming a complete autonomous reliability engineering platform?**
    Five core gaps: (1) **Closing the integration seams** (`CampaignCreateSerializer`, `LoopReview` <-> `ml_models`, `campaigns/reporting.py`, `coordinator.py` feature skew, frontend `Content-Type` headers, CLI `model list` & stale binary); (2) **Bridging Sim-to-Real** (training/validating `Noir-Predict`/`Noir-Detect` on real `TelemetryDatasetExport`s, porting `Noir-Explore` breakpoint discovery & combined faults to real Docker targets with `p95` traffic windows); (3) **Implementing missing intelligence engines** (`Noir-Diagnose` and `Noir-Plan`); (4) **Automating closed-loop learning & execution** (`Noir-Learn` background retraining, `TestingCampaign` fault dispatch + auto-draft proposals); and (5) **Hardening security & verification** (fixing `V01`/`V03`, sandboxing `pytest`, running all apps in CI, and adding frontend/E2E test coverage).

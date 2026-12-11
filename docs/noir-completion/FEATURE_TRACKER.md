# Feature ledger

Original statuses and dependency descriptions come from the detailed audit. Current status tracks independent reconciliation in this checkout. NOT_STARTED means verification is pending.

| ID | Feature | Original status | Current status | Priority | Dependencies | Implementation evidence | Test evidence |
|---|---|---|---|---|---|---|---|
| A01 | AI-powered regression test generation from failed fault experiments | PARTIAL | NOT_STARTED | Triage | Django, `chaos_reporting.generate_experiment_report`, `intelligence.templates`, `intelligence.redaction`. | Pending independent review | Pending |
| A02 | Regression generation from individual failed experiment criteria | PRESENT | NOT_STARTED | Triage | `FaultInjection`, `generate_experiment_report`. | Pending independent review | Pending |
| A03 | Automatic extraction of experiment hypotheses, expected behavior and actual behavior | PARTIAL | NOT_STARTED | Triage | `chaos_reporting`, `FaultInjection.config`. | Pending independent review | Pending |
| A04 | Evidence-grounded generation using experiment logs and observations | PARTIAL | NOT_STARTED | Triage | `FaultInjection`, `intelligence.redaction.redact_sensitive`. | Pending independent review | Pending |
| A05 | Structured regression test drafts containing setup, actions and assertions | PRESENT | NOT_STARTED | Triage | `DraftContent` serializer, `RegressionTestDraft` model. | Pending independent review | Pending |
| A06 | Evidence references attached to generated drafts | PRESENT | NOT_STARTED | Triage | `DraftContent`, `RegressionTestDraft.evidence`. | Pending independent review | Pending |
| A07 | Open questions and uncertainties included in generated drafts | PRESENT | NOT_STARTED | Triage | `DraftContent`, `RegressionPilotView`. | Pending independent review | Pending |
| A08 | Schema validation of generated AI output | PRESENT | NOT_STARTED | Triage | DRF serializers, `apps.intelligence.contracts`. | Pending independent review | Pending |
| A09 | Editable regression test drafts in the frontend | PRESENT | NOT_STARTED | Triage | `RegressionDraftReview.tsx`, `TestDraftView.patch`. | Pending independent review | Pending |
| A10 | Human approval workflow for generated tests | PRESENT | NOT_STARTED | Triage | `RegressionPilotView`, `ApprovedRegressionTest`, `RegressionPilot.tsx`. | Pending independent review | Pending |
| A11 | Regression draft rejection and regeneration | NOT_PRESENT | NOT_STARTED | Triage | `TestDraftView`, `RegressionDraftReview.tsx`. | Pending independent review | Pending |
| A12 | Regression draft versioning and revision history | PARTIAL | NOT_STARTED | Triage | `RegressionTestDraft`, `ApprovedRegressionTest`. | Pending independent review | Pending |
| A13 | Conversion of approved drafts into executable test code | PARTIAL | NOT_STARTED | Triage | `ApprovedRegressionTest`, `pytest` in target repo. | Pending independent review | Pending |
| A14 | Storage and retrieval of generated regression tests | PRESENT | NOT_STARTED | Triage | `RegressionTestDraft`, `ApprovedRegressionTest`. | Pending independent review | Pending |
| A15 | CLI execution of approved regression tests | PRESENT | NOT_STARTED | Triage | Local `pytest` installation, Git working tree, backend API. | Pending independent review | Pending |
| A16 | Deterministic assertions independent of LLM judgments | PRESENT | NOT_STARTED | Triage | `pytest`, `ApprovedRegressionTest`. | Pending independent review | Pending |
| A17 | Automatic verification of generated regression tests | NOT_PRESENT | NOT_STARTED | Triage | `ApprovedRegressionTest`, `cli/cmd/regression.go`. | Pending independent review | Pending |
| A18 | Linking regression execution results to originating fault experiments | PRESENT | NOT_STARTED | Triage | `RegressionExecution`, `ApprovedRegressionTest`, `RegressionTestDraft`. | Pending independent review | Pending |
| A19 | Regression test generation from natural-language acceptance criteria | PARTIAL | NOT_STARTED | Triage | `TestRequirement`, `intelligence.templates`. | Pending independent review | Pending |
| A20 | Regression test lifecycle management | PARTIAL | NOT_STARTED | Triage | `RegressionTestDraft`, `ApprovedRegressionTest`. | Pending independent review | Pending |
| A21 | Safe execution and sandboxing of generated code | PARTIAL | NOT_STARTED | P0 | `cli/internal/docker/manager.go`, `pytest`. | Pending independent review | Pending |
| B01 | AI-powered analysis of fault experiment results | PARTIAL | NOT_STARTED | Triage | `FaultInjection`, `chaos_reporting.py`. | Pending independent review | Pending |
| B02 | AI analysis of failed regression runs | PARTIAL | NOT_STARTED | Triage | `DeterministicExecutionController`, `NoirPolicyEngine`, `ExecutionDecision`. | Pending independent review | Pending |
| B03 | Automated analysis of execution logs | PARTIAL | NOT_STARTED | Triage | `TestCaseResult`, `StructuredLogEvent`, `FaultInjectionLog`. | Pending independent review | Pending |
| B04 | Identification of abnormal observed behavior | PRESENT | NOT_STARTED | Triage | `AnomalyBaseline`, `RegisteredModel` (`Noir-Detect`), `FindingDetector`. | Pending independent review | Pending |
| B05 | Generation of possible failure causes | PRESENT | NOT_STARTED | Triage | `FindingDetector`, `ExecutionObservation`. | Pending independent review | Pending |
| B06 | Explicit uncertainty reporting | PRESENT | NOT_STARTED | Triage | `DecisionExplanation`, `CampaignReport`, `chaos_reporting`. | Pending independent review | Pending |
| B07 | Recommended diagnostic checks | PRESENT | NOT_STARTED | Triage | `DecisionExplanation`, `RecommendationEngine`. | Pending independent review | Pending |
| B08 | Evidence-grounded explanations rather than unsupported conclusions | PRESENT | NOT_STARTED | Triage | `DecisionExplanation`, `MetricsAggregator`, `TelemetryObservation`. | Pending independent review | Pending |
| B09 | Structured AI run review generation | PRESENT | NOT_STARTED | Triage | `ExecutionDecision`, `AdaptiveDecisionRecord`. | Pending independent review | Pending |
| B10 | Persistent storage of AI reviews | PRESENT | NOT_STARTED | Triage | Django ORM. | Pending independent review | Pending |
| B11 | AI review history in the CLI | PARTIAL | NOT_STARTED | Triage | `cli/cmd/`, `IntelligenceDecisionListView`. | Pending independent review | Pending |
| B12 | AI review history in the frontend | PRESENT | NOT_STARTED | Triage | `/intelligence/status/`, `/ml/policies/`. | Pending independent review | Pending |
| B13 | Run ID and experiment ID traceability | PRESENT | NOT_STARTED | Triage | Django ORM foreign keys and `UUIDField`s. | Pending independent review | Pending |
| B14 | Flaky-test detection | PRESENT | NOT_STARTED | Triage | `TestRun`, `TestCaseResult`. | Pending independent review | Pending |
| B15 | AI-assisted flaky-test triage | PARTIAL | NOT_STARTED | Triage | `TestCaseResult`, `build_failure_group_summary`. | Pending independent review | Pending |
| B16 | Distinction between infrastructure failures and application failures | PARTIAL | NOT_STARTED | Triage | `NoirPolicyEngine`, `parseJUnitOutcome`, `CampaignReport`. | Pending independent review | Pending |
| B17 | Failure categorization | PARTIAL | NOT_STARTED | Triage | `FindingDetector`, `AnomalyDetector`, `LabExperimentRun`. | Pending independent review | Pending |
| B18 | Automated root-cause investigation | PARTIAL | NOT_STARTED | Triage | `chaos_reporting.py`, `apps.campaigns`. | Pending independent review | Pending |
| B19 | Correlation between telemetry, fault configuration and failure | PARTIAL | NOT_STARTED | Triage | `apps.telemetry`, `apps.ml_models`, `apps.campaigns`. | Pending independent review | Pending |
| B20 | Automated reliability report generation | PRESENT | NOT_STARTED | Triage | `FaultInjection`, `TestingCampaign`, `chaos_reporting.py`. | Pending independent review | Pending |
| B21 | Actionable reliability improvement recommendations | PRESENT | NOT_STARTED | Triage | `FaultInjection`, `chaos_reporting.py`, `templates.py`. | Pending independent review | Pending |
| C01 | AI-assisted regression execution loop | PARTIAL | NOT_STARTED | Triage | `NoirPolicyEngine`, `AdaptiveDecisionArbiter`, `CampaignOrchestrator`. | Pending independent review | Pending |
| C02 | Repeated execution of approved regression tests | PRESENT | NOT_STARTED | Triage | `ApprovedRegressionTest`, `pytest`. | Pending independent review | Pending |
| C03 | Automatic repeat-or-stop decisions | PRESENT | NOT_STARTED | Triage | `ExecutionDecision`, `AdaptiveDecisionRecord`. | Pending independent review | Pending |
| C04 | Minimum observation requirements | PARTIAL | NOT_STARTED | Triage | `AdaptivePolicy`, `statistical_evidence.py`. | Pending independent review | Pending |
| C05 | Configurable maximum attempt limits | PRESENT | NOT_STARTED | Triage | `NoirPolicyEngine`, `ExecutionBudgetManager`. | Pending independent review | Pending |
| C06 | Immediate stop on assertion failure | PRESENT | NOT_STARTED | Triage | `NoirPolicyEngine`, `AdaptiveDecisionArbiter`. | Pending independent review | Pending |
| C07 | Immediate stop on execution error | PRESENT | NOT_STARTED | Triage | `NoirPolicyEngine`, `ExecutionBudgetManager`. | Pending independent review | Pending |
| C08 | Continue testing when failure risk is elevated | PARTIAL | NOT_STARTED | Triage | `AdaptiveDecisionArbiter`, `NoirPredictPredictor`, `AnomalyDetector`. | Pending independent review | Pending |
| C09 | Continue testing when observations are insufficient | PRESENT | NOT_STARTED | Triage | `AdaptiveDecisionArbiter`, `NoirPolicyEngine`. | Pending independent review | Pending |
| C10 | Stop testing when risk is sufficiently low | PARTIAL | NOT_STARTED | Triage | `AdaptivePolicy`, `NoirPredictPredictor`, `CampaignOrchestrator`. | Pending independent review | Pending |
| C11 | Structured decision explanations | PRESENT | NOT_STARTED | Triage | `DecisionExplanation`, `AdaptiveDecisionRecord`. | Pending independent review | Pending |
| C12 | Execution decision history | PRESENT | NOT_STARTED | Triage | `ExecutionDecision`, `AdaptiveDecisionRecord`. | Pending independent review | Pending |
| C13 | Deterministic policy-based execution | PRESENT | NOT_STARTED | Triage | `NoirPolicyEngine`, `DeterministicExecutionController`. | Pending independent review | Pending |
| C14 | ML-assisted execution decisions | PARTIAL | NOT_STARTED | Triage | `NoirPredictPredictor`, `AdaptiveDecisionArbiter`, `CampaignOrchestrator`. | Pending independent review | Pending |
| C15 | Rule-based fallback when ML inference is unavailable | PRESENT | NOT_STARTED | Triage | `NoirPolicyEngine`, `AdaptiveDecisionArbiter`. | Pending independent review | Pending |
| C16 | Human-configurable execution policy | PARTIAL | NOT_STARTED | Triage | `AdaptivePolicy`, `AdaptivePoliciesView`. | Pending independent review | Pending |
| C17 | Execution budget enforcement | PRESENT | NOT_STARTED | Triage | `ExecutionBudgetManager`, `NoirPolicyEngine`. | Pending independent review | Pending |
| C18 | Integration with the Go CLI | PRESENT | NOT_STARTED | Triage | `cli/internal/api`, `LoopReview`, `CampaignOrchestrator`. | Pending independent review | Pending |
| C19 | Integration with the backend | PRESENT | NOT_STARTED | Triage | Django ORM, `apps.intelligence`, `apps.campaigns`, `apps.ml_models`. | Pending independent review | Pending |
| C20 | Visualization of repeated execution results | PARTIAL | NOT_STARTED | Triage | Recharts, `TestHistoryAnalytics.tsx`, `CampaignWorkspace.tsx`. | Pending independent review | Pending |
| D01 | A genuine custom failure prediction model | PRESENT | NOT_STARTED | Triage | `scikit-learn==1.9.1`, `numpy==2.5.5`, `LabDatasetVersion`. | Pending independent review | Pending |
| D02 | Prediction of the probability that the next execution will fail | PRESENT | NOT_STARTED | Triage | `NoirPredictPredictor`, `PlattCalibrator`. | Pending independent review | Pending |
| D03 | Logistic regression or another implemented ML algorithm | PRESENT | NOT_STARTED | Triage | `scikit-learn`. | Pending independent review | Pending |
| D04 | Historical execution outcome features | PRESENT | NOT_STARTED | Triage | `TemporalFeatureExtractor`, `ExecutionTelemetrySummary`. | Pending independent review | Pending |
| D05 | Execution duration features | PRESENT | NOT_STARTED | Triage | `ExecutionTelemetrySummary`, `TemporalFeatureExtractor`. | Pending independent review | Pending |
| D06 | Retry history features | NOT_PRESENT | NOT_STARTED | Triage | `ExecutionAttempt.infra_retry_number`, `TemporalFeatureExtractor`. | Pending independent review | Pending |
| D07 | Fault configuration features | PRESENT | NOT_STARTED | Triage | `FaultInjection`, `LabExperimentRun`. | Pending independent review | Pending |
| D08 | Environment and telemetry features | PARTIAL | NOT_STARTED | Triage | `ExecutionTelemetrySummary`, `TemporalFeatureExtractor`. | Pending independent review | Pending |
| D09 | Commit or application version features | NOT_PRESENT | NOT_STARTED | Triage | `TestRun.commit`, `PullRequestTestSelection`, `TemporalFeatureExtractor`. | Pending independent review | Pending |
| D10 | Feature preprocessing | PRESENT | NOT_STARTED | Triage | `numpy`. | Pending independent review | Pending |
| D11 | Model training pipeline | PRESENT | NOT_STARTED | Triage | `LabDatasetVersion`, `scikit-learn`, `registry.py`. | Pending independent review | Pending |
| D12 | Model serialization and persistence | PRESENT | NOT_STARTED | Triage | Django DB, `hashlib`. | Pending independent review | Pending |
| D13 | Local CPU-based inference | PRESENT | NOT_STARTED | Triage | `numpy`. | Pending independent review | Pending |
| D14 | Inference API | PRESENT | NOT_STARTED | Triage | `ModelPredictView`, `NoirPredictPredictor`. | Pending independent review | Pending |
| D15 | Integration with the adaptive execution loop | PARTIAL | NOT_STARTED | Triage | `AdaptiveDecisionArbiter`, `NoirPredictPredictor`. | Pending independent review | Pending |
| D16 | Prediction confidence or uncertainty | PARTIAL | NOT_STARTED | Triage | `NoirPredictPredictor`, `PlattCalibrator`. | Pending independent review | Pending |
| D17 | Probability calibration | PRESENT | NOT_STARTED | Triage | `PlattCalibrator`, `scikit-learn`. | Pending independent review | Pending |
| D18 | Brier score evaluation | PRESENT | NOT_STARTED | Triage | `scikit-learn.metrics.brier_score_loss`. | Pending independent review | Pending |
| D19 | Comparison against a rule-based prediction baseline | PRESENT | NOT_STARTED | Triage | `baselines.py`, `NoirPredictTrainer`. | Pending independent review | Pending |
| D20 | Independent training and testing datasets | PRESENT | NOT_STARTED | Triage | `LabDatasetBuilder`, `validate_records_no_leakage`. | Pending independent review | Pending |
| D21 | Handling of class imbalance | NOT_PRESENT | NOT_STARTED | Triage | `scikit-learn.linear_model.LogisticRegression`. | Pending independent review | Pending |
| D22 | Handling of insufficient data | PRESENT | NOT_STARTED | Triage | `NoirPredictTrainer`. | Pending independent review | Pending |
| D23 | Handling of censored observations | PRESENT | NOT_STARTED | Triage | `LabExperimentRunner`, `TelemetryDatasetExport`, `NoirPredictTrainer`. | Pending independent review | Pending |
| D24 | Prevention of training data leakage | PRESENT | NOT_STARTED | Triage | `validate_records_no_leakage`, `TemporalFeatureExtractor`. | Pending independent review | Pending |
| D25 | Model validation and promotion gates | PARTIAL | NOT_STARTED | Triage | `registry.py`, `NoirPredictTrainer`. | Pending independent review | Pending |
| D26 | Prediction history and auditability | PRESENT | NOT_STARTED | Triage | `ShadowPredictionRecord`, `AdaptiveDecisionRecord`. | Pending independent review | Pending |
| D27 | Fallback when prediction quality is insufficient | PRESENT | NOT_STARTED | Triage | `NoirPredictPredictor`, `AdaptiveDecisionArbiter`. | Pending independent review | Pending |
| E01 | A genuine custom anomaly detection model | PRESENT | NOT_STARTED | Triage | `scikit-learn`, `numpy`, `AnomalyBaseline`. | Pending independent review | Pending |
| E02 | Automated anomaly baseline generation | PRESENT | NOT_STARTED | Triage | `NoirDetectTrainer`, `AnomalyBaseline`. | Pending independent review | Pending |
| E03 | Detection of abnormal execution duration | PARTIAL | NOT_STARTED | Triage | `AnomalyDetector`, `ANOMALY_FEATURE_KEYS`. | Pending independent review | Pending |
| E04 | Detection of abnormal error rates | PRESENT | NOT_STARTED | Triage | `AnomalyDetector`, `IsolationForest`. | Pending independent review | Pending |
| E05 | Detection of abnormal dependency behavior | PARTIAL | NOT_STARTED | Triage | `ExecutionTelemetrySummary`, `AnomalyDetector`. | Pending independent review | Pending |
| E06 | Detection of abnormal resource utilization | PARTIAL | NOT_STARTED | Triage | `AnomalyDetector`, `cli/internal/telemetry`. | Pending independent review | Pending |
| E07 | Detection of abnormal latency | PRESENT | NOT_STARTED | Triage | `AnomalyDetector`, `AnomalyBaseline`. | Pending independent review | Pending |
| E08 | Multivariate anomaly detection | PRESENT | NOT_STARTED | Triage | `scikit-learn.ensemble.IsolationForest`, `numpy`. | Pending independent review | Pending |
| E09 | Anomaly scoring | PRESENT | NOT_STARTED | Triage | `AnomalyDetector`, `score_isolation_forest_json`. | Pending independent review | Pending |
| E10 | Configurable anomaly thresholds | PARTIAL | NOT_STARTED | Triage | `NoirDetectTrainer`, `AnomalyDetector`. | Pending independent review | Pending |
| E11 | Model training | PRESENT | NOT_STARTED | Triage | `LabDatasetVersion`, `NoirDetectTrainer`. | Pending independent review | Pending |
| E12 | Model evaluation | PARTIAL | NOT_STARTED | Triage | `NoirDetectTrainer`. | Pending independent review | Pending |
| E13 | Recall measurement | PRESENT | NOT_STARTED | Triage | `NoirDetectTrainer`. | Pending independent review | Pending |
| E14 | Precision measurement | NOT_PRESENT | NOT_STARTED | Triage | `NoirDetectTrainer`. | Pending independent review | Pending |
| E15 | False positive rate measurement | PRESENT | NOT_STARTED | Triage | `NoirDetectTrainer`. | Pending independent review | Pending |
| E16 | False negative measurement | NOT_PRESENT | NOT_STARTED | Triage | `NoirDetectTrainer`. | Pending independent review | Pending |
| E17 | Anomaly event generation | PRESENT | NOT_STARTED | Triage | `AnomalyDetector`, `AnomalyEvent`, `CampaignOrchestrator`. | Pending independent review | Pending |
| E18 | Persistent anomaly history | PRESENT | NOT_STARTED | Triage | `AnomalyEvent`. | Pending independent review | Pending |
| E19 | CLI anomaly inspection | PRESENT | NOT_STARTED | Triage | `cli/cmd/ml_commands.go`, `AnomalyListAssessView`. | Pending independent review | Pending |
| E20 | Frontend anomaly visualization | PARTIAL | NOT_STARTED | Triage | `AnomalyWorkspace.tsx`, `AnomalyListAssessView`. | Pending independent review | Pending |
| E21 | Anomaly acknowledgement and resolution actions | BROKEN | NOT_STARTED | Triage | `AnomalyEventActionView`, `AnomalyWorkspace.tsx`, `apiFetch`. | Pending independent review | Pending |
| E22 | Champion model deployment | PRESENT | NOT_STARTED | Triage | `RegisteredModel`, `ModelPromotionEvent`. | Pending independent review | Pending |
| E23 | Live inference integration | PARTIAL | NOT_STARTED | Triage | `CampaignOrchestrator`, `AnomalyDetector`. | Pending independent review | Pending |
| E24 | Anomaly explanations | PRESENT | NOT_STARTED | Triage | `AnomalyDetector`, `AnomalyEvent`. | Pending independent review | Pending |
| E25 | Integration with autonomous investigation | PARTIAL | NOT_STARTED | Triage | `AnomalyDetector`, `AdaptiveDecisionArbiter`, `CampaignOrchestrator`. | Pending independent review | Pending |
| F01 | Dedicated Noir-Diagnose model or equivalent functionality | NOT_PRESENT | NOT_STARTED | Triage | `apps.ml_models`, `apps.intelligence`. | Pending independent review | Pending |
| F02 | Failure classification training data | PARTIAL | NOT_STARTED | Triage | `LabDatasetVersion`, `LabExperimentRun`. | Pending independent review | Pending |
| F03 | ML-based failure classification | NOT_PRESENT | NOT_STARTED | Triage | `scikit-learn`, `LabDatasetVersion`. | Pending independent review | Pending |
| F04 | Prediction of likely failure categories | NOT_PRESENT | NOT_STARTED | Triage | `Noir-Diagnose`. | Pending independent review | Pending |
| F05 | Database failure diagnosis | PARTIAL | NOT_STARTED | Triage | `db_metrics`, `Noir-Diagnose`. | Pending independent review | Pending |
| F06 | Network failure diagnosis | PARTIAL | NOT_STARTED | Triage | `chaos_reporting.py`, `AnomalyDetector`. | Pending independent review | Pending |
| F07 | Resource exhaustion diagnosis | PARTIAL | NOT_STARTED | Triage | `chaos_reporting.py`, `AnomalyDetector`. | Pending independent review | Pending |
| F08 | Application logic failure diagnosis | NOT_PRESENT | NOT_STARTED | Triage | `TestCaseResult.message`, Git diff. | Pending independent review | Pending |
| F09 | Dependency failure diagnosis | PARTIAL | NOT_STARTED | Triage | `StructuredLogEvent`, `otel.py`. | Pending independent review | Pending |
| F10 | Configuration-related failure diagnosis | PARTIAL | NOT_STARTED | Triage | `chaos_reporting.py`. | Pending independent review | Pending |
| F11 | Multi-fault diagnosis | PARTIAL | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| F12 | Ranking of possible causes | NOT_PRESENT | NOT_STARTED | Triage | `chaos_reporting.py`. | Pending independent review | Pending |
| F13 | Confidence and uncertainty reporting | PRESENT | NOT_STARTED | Triage | `chaos_reporting.py`, `intelligence/reporting.py`. | Pending independent review | Pending |
| F14 | Evidence supporting each diagnosis | PRESENT | NOT_STARTED | Triage | `RootCauseIndicator`, `DecisionExplanation`. | Pending independent review | Pending |
| F15 | Recommended verification experiments | PARTIAL | NOT_STARTED | Triage | `ExperimentRecommendationsView`, `RecommendationEngine`. | Pending independent review | Pending |
| F16 | Distinction between correlation and causation | PARTIAL | NOT_STARTED | Triage | `intelligence/reporting.py`, `breakpoint_campaign.py`. | Pending independent review | Pending |
| F17 | Human feedback on diagnostic correctness | NOT_PRESENT | NOT_STARTED | Triage | `FaultInjection`, `ExecutionDecision`. | Pending independent review | Pending |
| F18 | Diagnosis integration with regression generation | NOT_PRESENT | NOT_STARTED | Triage | `TestDraftView`, `RootCauseIndicator`. | Pending independent review | Pending |
| F19 | Diagnosis model evaluation | NOT_PRESENT | NOT_STARTED | Triage | `Noir-Diagnose`, `LabDatasetVersion`. | Pending independent review | Pending |
| G01 | Dedicated Noir-Plan model or equivalent functionality | PARTIAL | NOT_STARTED | Triage | `ExperimentRecommendationsView`, `apps.campaigns.strategies`. | Pending independent review | Pending |
| G02 | Recommendation of the next reliability experiment | PRESENT | NOT_STARTED | Triage | `FaultInjection`, `chaos_reporting.py`. | Pending independent review | Pending |
| G03 | Experiment recommendations based on previous results | PRESENT | NOT_STARTED | Triage | `FaultInjection`, `generate_experiment_report`. | Pending independent review | Pending |
| G04 | Recommendations based on historical failures | PARTIAL | NOT_STARTED | Triage | `FaultInjection`, `TestCaseResult`. | Pending independent review | Pending |
| G05 | Identification of untested fault scenarios | PRESENT | NOT_STARTED | Triage | `FaultInjection`, `templates.py`. | Pending independent review | Pending |
| G06 | Reliability coverage gap detection | PRESENT | NOT_STARTED | Triage | `FaultInjection`, `PullRequestTestSelection`. | Pending independent review | Pending |
| G07 | Risk-based experiment prioritization | PARTIAL | NOT_STARTED | Triage | `strategies.py`, `templates.py`. | Pending independent review | Pending |
| G08 | Selection of fault types | PRESENT | NOT_STARTED | Triage | `templates.py`. | Pending independent review | Pending |
| G09 | Selection of fault intensity | PARTIAL | NOT_STARTED | Triage | `templates.py`, `breakpoint_campaign.py`. | Pending independent review | Pending |
| G10 | Selection of fault duration | PARTIAL | NOT_STARTED | Triage | `templates.py`, `chaos_reporting.py` (`MIN_SAMPLES_P95=10`). | Pending independent review | Pending |
| G11 | Selection of affected services or dependencies | PARTIAL | NOT_STARTED | Triage | `ProjectProfile.docker_containers`, `cli/internal/detector/docker_detector.go`. | Pending independent review | Pending |
| G12 | Selection of combined fault scenarios | PARTIAL | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| G13 | Experiment cost estimation | NOT_PRESENT | NOT_STARTED | Triage | `ExecutionTelemetrySummary`, `ExecutionBudgetManager`. | Pending independent review | Pending |
| G14 | Experiment budget enforcement | PRESENT | NOT_STARTED | Triage | `ExecutionBudgetManager`, `CampaignSafetyEngine`. | Pending independent review | Pending |
| G15 | Recommendation explanations | PRESENT | NOT_STARTED | Triage | `templates.py`, `pr_selection.py`, `breakpoint_campaign.py`. | Pending independent review | Pending |
| G16 | Safety-aware experiment planning | PRESENT | NOT_STARTED | Triage | `CampaignSafetyEngine`, `LabExperimentRunner`. | Pending independent review | Pending |
| G17 | Automatic experiment sequencing | PARTIAL | NOT_STARTED | Triage | `CampaignOrchestrator`, `strategies.py`. | Pending independent review | Pending |
| G18 | Adaptation of plans to newly observed results | PARTIAL | NOT_STARTED | Triage | `breakpoint_campaign.py`, `AdaptiveDecisionArbiter`. | Pending independent review | Pending |
| H01 | Test recommendation based on Git changes | PRESENT | NOT_STARTED | Triage | Git CLI, `noir.test-map.json`, `TestCaseResult`. | Pending independent review | Pending |
| H02 | Pull request-based test selection | PRESENT | NOT_STARTED | Triage | `PullRequestTestSelection`, `cli/cmd/recommend.go`. | Pending independent review | Pending |
| H03 | Git commit analysis | PARTIAL | NOT_STARTED | Triage | `git` binary. | Pending independent review | Pending |
| H04 | Changed file analysis | PRESENT | NOT_STARTED | Triage | `fnmatch.fnmatchcase`, `noir.test-map.json`. | Pending independent review | Pending |
| H05 | Mapping between source code and regression tests | PARTIAL | NOT_STARTED | Triage | `noir.test-map.json`, `TestCaseResult`. | Pending independent review | Pending |
| H06 | Automatic test inventory discovery | PARTIAL | NOT_STARTED | Triage | `test_detector.go`. | Pending independent review | Pending |
| H07 | Historical failure-based test selection | PRESENT | NOT_STARTED | Triage | `TestCaseResult`, `PullRequestTestSelection`. | Pending independent review | Pending |
| H08 | Dependency-aware test selection | NOT_PRESENT | NOT_STARTED | Triage | `Lynx`, `noir.test-map.json`. | Pending independent review | Pending |
| H09 | Risk-based test prioritization | PARTIAL | NOT_STARTED | Triage | `pr_selection.py`, `strategies.py`, `NoirPredictPredictor`. | Pending independent review | Pending |
| H10 | Ranking of recommended regression tests | PRESENT | NOT_STARTED | Triage | `PullRequestTestSelection`. | Pending independent review | Pending |
| H11 | Explanation of each recommendation | PRESENT | NOT_STARTED | Triage | `build_pr_selection_explanation`, `PullRequestTests.tsx`. | Pending independent review | Pending |
| H12 | Execution of recommended test subsets | NOT_PRESENT | NOT_STARTED | Triage | `cli/cmd/recommend.go`, `cli/cmd/test.go`. | Pending independent review | Pending |
| H13 | Measurement of test selection effectiveness | PRESENT | NOT_STARTED | Triage | `PullRequestTestSelection`, `TestCaseResult`. | Pending independent review | Pending |
| H14 | Integration with Git repositories | PARTIAL | NOT_STARTED | Triage | `git` CLI. | Pending independent review | Pending |
| H15 | Integration with pull request workflows | NOT_PRESENT | NOT_STARTED | Triage | GitHub API / CI workflow. | Pending independent review | Pending |
| H16 | CI/CD integration for recommended tests | NOT_PRESENT | NOT_STARTED | Triage | `.github/workflows/`, `cli/cmd/recommend.go`. | Pending independent review | Pending |
| I01 | Configurable adaptive execution engine | PRESENT | NOT_STARTED | Triage | `AdaptivePolicy`, `AdaptiveDecisionArbiter`. | Pending independent review | Pending |
| I02 | Rule-based risk estimation | PRESENT | NOT_STARTED | Triage | `baselines.py`, `NoirPolicyEngine`. | Pending independent review | Pending |
| I03 | ML-based risk estimation | PRESENT | NOT_STARTED | Triage | `NoirPredictPredictor`, `AdaptiveDecisionArbiter`. | Pending independent review | Pending |
| I04 | Hybrid rule-based and ML decision-making | PRESENT | NOT_STARTED | Triage | `AdaptiveDecisionArbiter`, `NoirPolicyEngine`, `AnomalyDetector`. | Pending independent review | Pending |
| I05 | Dynamic stopping conditions | PRESENT | NOT_STARTED | Triage | `AdaptiveDecisionArbiter`, `CampaignOrchestrator`. | Pending independent review | Pending |
| I06 | Adaptive attempt allocation | PARTIAL | NOT_STARTED | Triage | `ExecutionBudgetManager`, `AdaptiveDecisionArbiter`. | Pending independent review | Pending |
| I07 | Confidence-aware stopping | PRESENT | NOT_STARTED | Triage | `statistical_evidence.py`, `AdaptivePolicy`. | Pending independent review | Pending |
| I08 | Failure-aware stopping | PRESENT | NOT_STARTED | Triage | `AdaptiveDecisionArbiter`, `StopOnFailureStrategy`. | Pending independent review | Pending |
| I09 | Execution cost reduction | PRESENT | NOT_STARTED | Triage | `AdaptivePolicySimulator`, `LabDatasetVersion`. | Pending independent review | Pending |
| I10 | Policy simulation | PRESENT | NOT_STARTED | Triage | `AdaptivePolicySimulator`, `LabDatasetVersion`. | Pending independent review | Pending |
| I11 | Policy inspection | PRESENT | NOT_STARTED | Triage | `AdaptivePoliciesView`. | Pending independent review | Pending |
| I12 | Comparison with fixed-attempt execution | PRESENT | NOT_STARTED | Triage | `AdaptivePolicySimulator`. | Pending independent review | Pending |
| I13 | Measurement of saved execution attempts | PRESENT | NOT_STARTED | Triage | `AdaptiveSimulationResult`, `CampaignReport`. | Pending independent review | Pending |
| I14 | Measurement of missed failures | PRESENT | NOT_STARTED | Triage | `AdaptivePolicySimulator`. | Pending independent review | Pending |
| I15 | False early-stop analysis | PARTIAL | NOT_STARTED | Triage | `AdaptivePolicySimulator`. | Pending independent review | Pending |
| I16 | Policy configuration persistence | PRESENT | NOT_STARTED | Triage | Django ORM. | Pending independent review | Pending |
| I17 | Policy versioning | NOT_PRESENT | NOT_STARTED | Triage | `AdaptivePolicy`, `AdaptiveDecisionRecord`. | Pending independent review | Pending |
| I18 | Decision reproducibility | PARTIAL | NOT_STARTED | Triage | `ExecutionDecision`, `AdaptiveDecisionRecord`, `ShadowPredictionRecord`. | Pending independent review | Pending |
| I19 | Safe fallback behavior | PRESENT | NOT_STARTED | Triage | `AdaptiveDecisionArbiter`, `NoirPolicyEngine`. | Pending independent review | Pending |
| I20 | Production policy enforcement | PARTIAL | NOT_STARTED | Triage | `CampaignSafetyEngine`, `AdaptivePolicy`, `NoirPredictPredictor`. | Pending independent review | Pending |
| J01 | Dedicated Noir-Explore component or equivalent functionality | PARTIAL | NOT_STARTED | Triage | `noir-lab/applications/shop_service.py`, `backend/apps/lab/`. | Pending independent review | Pending |
| J02 | Automatic identification of system breaking points | PARTIAL | NOT_STARTED | Triage | `breakpoint_campaign.py`, `shop_service.py`. | Pending independent review | Pending |
| J03 | Fault intensity exploration | PARTIAL | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| J04 | Network-delay exploration | PRESENT | NOT_STARTED | Triage | `LabApplicationState`. | Pending independent review | Pending |
| J05 | CPU pressure exploration | PARTIAL | NOT_STARTED | Triage | `shop_service.py`. | Pending independent review | Pending |
| J06 | Memory pressure exploration | NOT_PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`, `shop_service.py` (`memory_stress`). | Pending independent review | Pending |
| J07 | Dependency failure exploration | PARTIAL | NOT_STARTED | Triage | `LabApplicationState`. | Pending independent review | Pending |
| J08 | Numerical prediction of the next experiment setting | PRESENT | NOT_STARTED | Triage | Python `math` stdlib. | Pending independent review | Pending |
| J09 | Linear interpolation or regression-based breakpoint estimation | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| J10 | Endpoint bracketing | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| J11 | Midpoint or binary-search fallback | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| J12 | Adaptive search-space refinement | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| J13 | Identification of adjacent passing and failing settings | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| J14 | Configurable latency or reliability thresholds | PARTIAL | NOT_STARTED | Triage | `breakpoint_campaign.py`, `LabBreakpointView`. | Pending independent review | Pending |
| J15 | Configurable search resolution | NOT_PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`, `LabBreakpointView`, `cli/cmd/lab.go`. | Pending independent review | Pending |
| J16 | Baseline validation before fault injection | PRESENT | NOT_STARTED | Triage | `LabApplicationState`, `breakpoint_campaign.py`. | Pending independent review | Pending |
| J17 | Recovery validation after fault removal | PRESENT | NOT_STARTED | Triage | `LabApplicationState.clear_fault`, `breakpoint_campaign.py`. | Pending independent review | Pending |
| J18 | Repeated trials using controlled seeds | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| J19 | Detection of inconsistent trial results | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| J20 | Inconclusive result handling | PRESENT | NOT_STARTED | Triage | `LabBreakpointView`. | Pending independent review | Pending |
| J21 | Early stopping when the baseline fails | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| J22 | Early stopping when recovery fails | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| J23 | No-failure-observed result handling | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`, `LabBreakpointView`. | Pending independent review | Pending |
| J24 | Detailed evidence for each selected experiment | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`, `TestRun`. | Pending independent review | Pending |
| J25 | Explanation of why the next fault setting was selected | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| J26 | Search termination and bounded experiment counts | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| J27 | Standalone breakpoint campaign runner | PRESENT | NOT_STARTED | Triage | Python 3 stdlib, `noir-lab/applications/shop_service.py`. | Pending independent review | Pending |
| J28 | Breakpoint campaign CLI command | PARTIAL | NOT_STARTED | Triage | `cli/cmd/lab.go`, `LabBreakpointView`. | Pending independent review | Pending |
| J29 | Breakpoint campaign backend API | PRESENT | NOT_STARTED | Triage | `LabBreakpointView`, `TestRun`. | Pending independent review | Pending |
| J30 | Storage of breakpoint reports in project test-run history | PRESENT | NOT_STARTED | Triage | `TestRun` model. | Pending independent review | Pending |
| J31 | Breakpoint report visualization | NOT_PRESENT | NOT_STARTED | Triage | `NoirLabWorkspace.tsx`, `Recharts`. | Pending independent review | Pending |
| J32 | Detection or handling of non-monotonic system behavior | PARTIAL | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| J33 | Integration with real deployed applications | NOT_PRESENT | NOT_STARTED | Triage | `cli/internal/faults/`, `cli/internal/docker/`. | Pending independent review | Pending |
| J34 | Integration with real infrastructure metrics | NOT_PRESENT | NOT_STARTED | Triage | `apps.telemetry`, `cli/internal/docker`. | Pending independent review | Pending |
| J35 | Traffic-window and percentile-based latency measurements | NOT_PRESENT | NOT_STARTED | Triage | `workloads/generator.py`, `chaos_reporting.py`. | Pending independent review | Pending |
| J36 | Multidimensional breakpoint exploration | NOT_PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| K01 | Simultaneous injection of multiple faults | PARTIAL | NOT_STARTED | Triage | `breakpoint_campaign.py`, `shop_service.py`. | Pending independent review | Pending |
| K02 | Network and CPU fault combination | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`, `shop_service.py`. | Pending independent review | Pending |
| K03 | Individual fault control experiments | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| K04 | Combined fault control experiments | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| K05 | Verification that individual faults pass independently | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| K06 | Detection of failures caused by overlapping faults | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| K07 | Combination attribution | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| K08 | Evidence for `requires_combination_in_trials` | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`, `TestRun`. | Pending independent review | Pending |
| K09 | Controlled fault removal | PRESENT | NOT_STARTED | Triage | `ActiveFaultLease`, `LabApplicationState`, `cli/internal/faults`. | Pending independent review | Pending |
| K10 | Recovery verification | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`, `experiment.go`, `CampaignOrchestrator`. | Pending independent review | Pending |
| K11 | Sequential fault combinations | NOT_PRESENT | NOT_STARTED | Triage | `scenarios/library.py`, `CampaignOrchestrator`. | Pending independent review | Pending |
| K12 | Exploration of more than two fault dimensions | NOT_PRESENT | NOT_STARTED | Triage | `shop_service.py`, `breakpoint_campaign.py`. | Pending independent review | Pending |
| K13 | Automatic identification of relevant fault combinations | NOT_PRESENT | NOT_STARTED | Triage | `ExperimentRecommendationsView`, `Lynx`. | Pending independent review | Pending |
| K14 | Fault interaction analysis | PARTIAL | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| K15 | Reproducibility of combined fault failures | PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| K16 | Regression generation from combined fault failures | NOT_PRESENT | NOT_STARTED | Triage | `TestDraftView`, `LabBreakpointView`, `templates.py`. | Pending independent review | Pending |
| K17 | Combined fault exploration against real applications | NOT_PRESENT | NOT_STARTED | Triage | `cli/internal/faults/`, `CampaignSafetyEngine`. | Pending independent review | Pending |
| L01 | Autonomous campaign creation | PARTIAL | NOT_STARTED | Triage | `TestingCampaign`, `ApprovedRegressionTest`. | Pending independent review | Pending |
| L02 | Campaign execution engine | PRESENT | NOT_STARTED | Triage | `CampaignOrchestrator`, `cli/cmd/campaign.go`. | Pending independent review | Pending |
| L03 | Sequential experiment execution | PRESENT | NOT_STARTED | Triage | `CampaignOrchestrator`, `SequentialStrategy`. | Pending independent review | Pending |
| L04 | Adaptive selection of subsequent experiments | PARTIAL | NOT_STARTED | Triage | `CampaignOrchestrator`, `strategies.py`. | Pending independent review | Pending |
| L05 | Autonomous failure investigation | NOT_PRESENT | NOT_STARTED | Triage | `CampaignOrchestrator`, `Noir-Diagnose`. | Pending independent review | Pending |
| L06 | Autonomous anomaly investigation | PARTIAL | NOT_STARTED | Triage | `AnomalyDetector`, `CampaignOrchestrator`. | Pending independent review | Pending |
| L07 | Campaign hypothesis generation | NOT_PRESENT | NOT_STARTED | Triage | `TestingCampaign`, `HypothesisEvaluator`. | Pending independent review | Pending |
| L08 | Automated hypothesis verification | PARTIAL | NOT_STARTED | Triage | `HypothesisEvaluator`, `CampaignReport`. | Pending independent review | Pending |
| L09 | Intelligent campaign termination | PRESENT | NOT_STARTED | Triage | `CampaignOrchestrator`, `AdaptiveDecisionArbiter`. | Pending independent review | Pending |
| L10 | Fault intensity adjustment during campaigns | PARTIAL | NOT_STARTED | Triage | `breakpoint_campaign.py`, `CampaignOrchestrator`. | Pending independent review | Pending |
| L11 | Campaign execution budgets | PRESENT | NOT_STARTED | Triage | `ExecutionBudgetManager`. | Pending independent review | Pending |
| L12 | Campaign safety limits | PRESENT | NOT_STARTED | Triage | `CampaignSafetyEngine`. | Pending independent review | Pending |
| L13 | Campaign cancellation | PRESENT | NOT_STARTED | Triage | `CampaignOrchestrator`, `ActiveFaultLease`. | Pending independent review | Pending |
| L14 | Campaign pause and resume | PRESENT | NOT_STARTED | Triage | `CampaignOrchestrator`. | Pending independent review | Pending |
| L15 | Campaign checkpointing | PARTIAL | NOT_STARTED | Triage | `TestingCampaign`, `ExecutionAttempt`. | Pending independent review | Pending |
| L16 | Campaign history | PRESENT | NOT_STARTED | Triage | Django ORM. | Pending independent review | Pending |
| L17 | Campaign result persistence | PRESENT | NOT_STARTED | Triage | `CampaignReport`. | Pending independent review | Pending |
| L18 | Autonomous generation of regression drafts | NOT_PRESENT | NOT_STARTED | Triage | `CampaignOrchestrator`, `TestDraftView`. | Pending independent review | Pending |
| L19 | Human approval checkpoints | PARTIAL | NOT_STARTED | Triage | `CampaignOrchestrator`. | Pending independent review | Pending |
| L20 | Autonomous reliability summaries | PRESENT | NOT_STARTED | Triage | `CampaignReport`, `CollectiveReportAggregator`. | Pending independent review | Pending |
| L21 | Campaign integration with Noir-Predict | PARTIAL | NOT_STARTED | Triage | `CampaignOrchestrator`, `NoirPredictPredictor`. | Pending independent review | Pending |
| L22 | Campaign integration with Noir-Detect | PRESENT | NOT_STARTED | Triage | `CampaignOrchestrator`, `AnomalyDetector`. | Pending independent review | Pending |
| L23 | Campaign integration with Noir-Diagnose | NOT_PRESENT | NOT_STARTED | Triage | `apps.campaigns`, `Noir-Diagnose`. | Pending independent review | Pending |
| L24 | Campaign integration with Noir-Plan | NOT_PRESENT | NOT_STARTED | Triage | `apps.campaigns`, `Noir-Plan`. | Pending independent review | Pending |
| L25 | Campaign integration with breakpoint exploration | NOT_PRESENT | NOT_STARTED | Triage | `apps.campaigns`, `breakpoint_campaign.py`. | Pending independent review | Pending |
| L26 | End-to-end Inject -> Observe -> Analyze -> Generate -> Verify -> Repeat workflow | PARTIAL | NOT_STARTED | Triage | All Noir subsystems. | Pending independent review | Pending |
| M01 | Dedicated Noir Lab environment | PRESENT | NOT_STARTED | Triage | Python stdlib, SQLite in-memory, `ThreadingHTTPServer`. | Pending independent review | Pending |
| M02 | Simulated application fixtures | PRESENT | NOT_STARTED | Triage | Python `sqlite3`, `http.server`, `queue`, `tracemalloc`. | Pending independent review | Pending |
| M03 | Shop service simulation | PRESENT | NOT_STARTED | Triage | `shop_service.py`. | Pending independent review | Pending |
| M04 | Healthy application variants | PRESENT | NOT_STARTED | Triage | `VARIANT_DEFINITIONS`. | Pending independent review | Pending |
| M05 | Intentionally faulty application variants | PRESENT | NOT_STARTED | Triage | `VARIANT_DEFINITIONS`. | Pending independent review | Pending |
| M06 | Database dependency simulation | PRESENT | NOT_STARTED | Triage | `sqlite3`, `shop_service.py`. | Pending independent review | Pending |
| M07 | Network fault simulation | PRESENT | NOT_STARTED | Triage | `shop_service.py`, `scenarios/library.py`. | Pending independent review | Pending |
| M08 | CPU fault simulation | PRESENT | NOT_STARTED | Triage | `shop_service.py`, `library.py`. | Pending independent review | Pending |
| M09 | Memory fault simulation | PRESENT | NOT_STARTED | Triage | `tracemalloc`, `shop_service.py`. | Pending independent review | Pending |
| M10 | Intermittent failure simulation | PRESENT | NOT_STARTED | Triage | `random.Random`. | Pending independent review | Pending |
| M11 | Controlled latency simulation | PRESENT | NOT_STARTED | Triage | `time.sleep`, `shop_service.py`. | Pending independent review | Pending |
| M12 | Reproducible experiment seeds | PRESENT | NOT_STARTED | Triage | Python `random.Random`, `numpy` / `sklearn` `random_state`. | Pending independent review | Pending |
| M13 | Fault scenario catalog | PRESENT | NOT_STARTED | Triage | `library.py`. | Pending independent review | Pending |
| M14 | Application variant catalog | PRESENT | NOT_STARTED | Triage | `VARIANT_DEFINITIONS`. | Pending independent review | Pending |
| M15 | Smoke execution profile | PRESENT | NOT_STARTED | Triage | `LabExperimentRunner`. | Pending independent review | Pending |
| M16 | Development execution profile | PRESENT | NOT_STARTED | Triage | `LabExperimentRunner`. | Pending independent review | Pending |
| M17 | Larger training execution profiles | PARTIAL | NOT_STARTED | Triage | `LabExperimentRunner`, `LabCampaignRunView`. | Pending independent review | Pending |
| M18 | Automated scenario execution | PRESENT | NOT_STARTED | Triage | `create_lab_server`, `run_workload`, `TelemetryIngestionPipeline`. | Pending independent review | Pending |
| M19 | Experiment matrix generation | PRESENT | NOT_STARTED | Triage | `LabExperimentRunner`. | Pending independent review | Pending |
| M20 | Ground-truth labels | PRESENT | NOT_STARTED | Triage | `LabExperimentRun`, `LabDatasetBuilder`. | Pending independent review | Pending |
| M21 | Automated training data generation | PRESENT | NOT_STARTED | Triage | `LabDatasetBuilder`, `LabDatasetVersion`. | Pending independent review | Pending |
| M22 | Integration with model training | PRESENT | NOT_STARTED | Triage | `LabDatasetVersion`, `NoirPredictTrainer`, `NoirDetectTrainer`. | Pending independent review | Pending |
| M23 | Lab experiment history | PRESENT | NOT_STARTED | Triage | `LabExperimentRun`, `LabDatasetVersion`. | Pending independent review | Pending |
| M24 | Safe fixture cleanup | PRESENT | NOT_STARTED | Triage | `contextlib.closing`, `ThreadingHTTPServer`. | Pending independent review | Pending |
| M25 | Lab CLI integration | PARTIAL | NOT_STARTED | Triage | `cli/cmd/lab.go`, `apps.lab.urls`. | Pending independent review | Pending |
| M26 | Lab backend API integration | PRESENT | NOT_STARTED | Triage | `apps.lab`. | Pending independent review | Pending |
| M27 | Lab frontend integration | BROKEN | NOT_STARTED | Triage | `NoirLabWorkspace.tsx`, `apiFetch`. | Pending independent review | Pending |
| M28 | Clear distinction between simulated and real measurements | PRESENT | NOT_STARTED | Triage | `TestRun`, `TestHistoryAnalytics.tsx`. | Pending independent review | Pending |
| N01 | Structured telemetry collection | PRESENT | NOT_STARTED | Triage | `apps.telemetry`. | Pending independent review | Pending |
| N02 | Collection of execution outcomes | PRESENT | NOT_STARTED | Triage | `cli/cmd/test.go`, `cli/cmd/run.go`, `TestRunListCreateView`. | Pending independent review | Pending |
| N03 | Collection of execution durations | PRESENT | NOT_STARTED | Triage | `cli/internal/telemetry`, `apps.telemetry`. | Pending independent review | Pending |
| N04 | Collection of fault settings | PRESENT | NOT_STARTED | Triage | `apps.telemetry`, `apps.campaigns`, `apps.projects`. | Pending independent review | Pending |
| N05 | Collection of resource metrics | PARTIAL | NOT_STARTED | Triage | `cli/internal/docker`, `cli/internal/telemetry`. | Pending independent review | Pending |
| N06 | Collection of dependency metrics | PARTIAL | NOT_STARTED | Triage | `apps.telemetry`, `otel.py`. | Pending independent review | Pending |
| N07 | Collection of retry sequences | PARTIAL | NOT_STARTED | Triage | `ExecutionAttempt`, `TemporalFeatureExtractor`. | Pending independent review | Pending |
| N08 | Collection of application version information | PARTIAL | NOT_STARTED | Triage | `git`, `cli/internal/docker`. | Pending independent review | Pending |
| N09 | Collection of environment information | PRESENT | NOT_STARTED | Triage | `apps.telemetry`, `apps.projects`. | Pending independent review | Pending |
| N10 | Collection of failure labels | PRESENT | NOT_STARTED | Triage | `LabExperimentRun`, `TelemetryDatasetExporter`. | Pending independent review | Pending |
| N11 | Historical telemetry storage | PRESENT | NOT_STARTED | Triage | Django DB. | Pending independent review | Pending |
| N12 | Automatic dataset building | PRESENT | NOT_STARTED | Triage | `LabDatasetBuilder`. | Pending independent review | Pending |
| N13 | Dataset export | PRESENT | NOT_STARTED | Triage | `LabDatasetExportView`, `TelemetryDatasetExportView`. | Pending independent review | Pending |
| N14 | Dataset versioning | PRESENT | NOT_STARTED | Triage | `LabDatasetVersion`. | Pending independent review | Pending |
| N15 | Dataset lineage | PRESENT | NOT_STARTED | Triage | `LabDatasetVersion`, `RegisteredModel`, `TelemetryDatasetExport`. | Pending independent review | Pending |
| N16 | Dataset schema validation | PRESENT | NOT_STARTED | Triage | `LabDatasetValidateView`. | Pending independent review | Pending |
| N17 | Missing-value handling | PRESENT | NOT_STARTED | Triage | `NoirPredictVectorizer`, `NoirDetectTrainer`. | Pending independent review | Pending |
| N18 | Feature engineering | PRESENT | NOT_STARTED | Triage | `TemporalFeatureExtractor`, `ExecutionTelemetrySummary`. | Pending independent review | Pending |
| N19 | Feature consistency between training and inference | PARTIAL | NOT_STARTED | Triage | `lab/runner.py`, `campaigns/coordinator.py`, `TemporalFeatureExtractor`. | Pending independent review | Pending |
| N20 | Dataset leakage detection | PRESENT | NOT_STARTED | Triage | `LabDatasetBuilder`, `validate_records_no_leakage`. | Pending independent review | Pending |
| N21 | Duplicate sample handling | PRESENT | NOT_STARTED | Triage | `TelemetryObservation`, `LabDatasetBuilder`. | Pending independent review | Pending |
| N22 | Grouped or chronological dataset splitting | PRESENT | NOT_STARTED | Triage | `LabDatasetBuilder`. | Pending independent review | Pending |
| N23 | Prevention of run-level and project-level leakage | PRESENT | NOT_STARTED | Triage | `LabDatasetBuilder`, `ProjectScopedView`. | Pending independent review | Pending |
| N24 | Class distribution reporting | PRESENT | NOT_STARTED | Triage | `LabDatasetBuilder`. | Pending independent review | Pending |
| N25 | Dataset quality reporting | PRESENT | NOT_STARTED | Triage | `TelemetryQualityView`, `LabDatasetBuilder`. | Pending independent review | Pending |
| N26 | Handling of censored observations | PRESENT | NOT_STARTED | Triage | `LabExperimentRunner`, `TelemetryDatasetExporter`. | Pending independent review | Pending |
| N27 | Real-world dataset ingestion | PARTIAL | NOT_STARTED | Triage | `apps.telemetry`, `apps.ml_models`. | Pending independent review | Pending |
| N28 | Separation of synthetic and real datasets | PRESENT | NOT_STARTED | Triage | `TelemetryDatasetExporter`, `LabExperimentRunner`. | Pending independent review | Pending |
| N29 | Privacy-aware telemetry collection | PRESENT | NOT_STARTED | Triage | `redact_sensitive`, `ALLOWED_ATTRIBUTE_KEYS`. | Pending independent review | Pending |
| N30 | Reproducible dataset construction | PRESENT | NOT_STARTED | Triage | `LabDatasetBuilder`, `hashlib.sha256`. | Pending independent review | Pending |
| O01 | Local model training pipeline | PRESENT | NOT_STARTED | Triage | `scikit-learn==1.9.1`, `numpy==2.5.5`, `LabDatasetVersion`. | Pending independent review | Pending |
| O02 | Automated feature preparation | PRESENT | NOT_STARTED | Triage | `numpy`. | Pending independent review | Pending |
| O03 | Configurable training parameters | PARTIAL | NOT_STARTED | Triage | `ModelTrainView`, `cli/cmd/ml_commands.go`. | Pending independent review | Pending |
| O04 | Algorithm selection | PARTIAL | NOT_STARTED | Triage | `scikit-learn`. | Pending independent review | Pending |
| O05 | Hyperparameter configuration | PARTIAL | NOT_STARTED | Triage | `NoirPredictTrainer`, `NoirDetectTrainer`. | Pending independent review | Pending |
| O06 | Reproducible random seeds | PRESENT | NOT_STARTED | Triage | `numpy`, `scikit-learn`. | Pending independent review | Pending |
| O07 | Model evaluation pipeline | PARTIAL | NOT_STARTED | Triage | `baselines.py`, `detect_pipeline.py`. | Pending independent review | Pending |
| O08 | Baseline model comparison | PRESENT | NOT_STARTED | Triage | `baselines.py`, `NoirPredictTrainer`. | Pending independent review | Pending |
| O09 | Training metric persistence | PRESENT | NOT_STARTED | Triage | `RegisteredModel`. | Pending independent review | Pending |
| O10 | Evaluation metric persistence | PRESENT | NOT_STARTED | Triage | `RegisteredModel`, `ModelPromotionEvent`. | Pending independent review | Pending |
| O11 | Model artifact persistence | PRESENT | NOT_STARTED | Triage | Django DB. | Pending independent review | Pending |
| O12 | Training failure handling | PRESENT | NOT_STARTED | Triage | `ModelTrainView`. | Pending independent review | Pending |
| O13 | Insufficient dataset handling | PRESENT | NOT_STARTED | Triage | `NoirPredictTrainer`, `NoirDetectTrainer`. | Pending independent review | Pending |
| O14 | Independent validation datasets | PRESENT | NOT_STARTED | Triage | `LabDatasetBuilder`. | Pending independent review | Pending |
| O15 | Independent test datasets | PARTIAL | NOT_STARTED | Triage | `NoirPredictTrainer`, `NoirDetectTrainer`. | Pending independent review | Pending |
| O16 | Automated model quality gates | PARTIAL | NOT_STARTED | Triage | `NoirPredictTrainer`, `NoirDetectTrainer`. | Pending independent review | Pending |
| O17 | Prevention of invalid model deployment | PRESENT | NOT_STARTED | Triage | `registry.py`, `predict_pipeline.py`. | Pending independent review | Pending |
| O18 | CPU-only training support | PRESENT | NOT_STARTED | Triage | `scikit-learn`, `numpy`. | Pending independent review | Pending |
| O19 | CPU-only inference support | PRESENT | NOT_STARTED | Triage | `numpy`. | Pending independent review | Pending |
| O20 | Training reproducibility | PRESENT | NOT_STARTED | Triage | `RegisteredModel`, `LabDatasetVersion`. | Pending independent review | Pending |
| O21 | CLI-accessible model training | PRESENT | NOT_STARTED | Triage | `cli/cmd/ml_commands.go`, `ModelTrainView`. | Pending independent review | Pending |
| O22 | Training job tracking | NOT_PRESENT | NOT_STARTED | Triage | Django / async worker. | Pending independent review | Pending |
| P01 | Central model registry | PRESENT | NOT_STARTED | Triage | Django DB. | Pending independent review | Pending |
| P02 | Model family identification | PRESENT | NOT_STARTED | Triage | `RegisteredModel`. | Pending independent review | Pending |
| P03 | Model versioning | PRESENT | NOT_STARTED | Triage | `RegisteredModel`. | Pending independent review | Pending |
| P04 | Model metadata | PRESENT | NOT_STARTED | Triage | `RegisteredModel`. | Pending independent review | Pending |
| P05 | Model artifact storage | PRESENT | NOT_STARTED | Triage | `artifacts.py`. | Pending independent review | Pending |
| P06 | Dataset-to-model lineage | PRESENT | NOT_STARTED | Triage | `RegisteredModel`, `LabDatasetVersion`. | Pending independent review | Pending |
| P07 | Model training configuration history | PRESENT | NOT_STARTED | Triage | `RegisteredModel`. | Pending independent review | Pending |
| P08 | Model performance history | PRESENT | NOT_STARTED | Triage | `RegisteredModel`, `ModelDriftReport`. | Pending independent review | Pending |
| P09 | Candidate model registration | PRESENT | NOT_STARTED | Triage | `RegisteredModel`. | Pending independent review | Pending |
| P10 | Model validation states | PRESENT | NOT_STARTED | Triage | `registry.py`. | Pending independent review | Pending |
| P11 | Model approval | PRESENT | NOT_STARTED | Triage | `registry.py`, `ModelTransitionView`. | Pending independent review | Pending |
| P12 | Model rejection | PRESENT | NOT_STARTED | Triage | `registry.py`. | Pending independent review | Pending |
| P13 | Shadow-mode evaluation | PRESENT | NOT_STARTED | Triage | `ShadowPredictionRecord`, `AdaptiveDecisionArbiter`. | Pending independent review | Pending |
| P14 | Champion model selection | PRESENT | NOT_STARTED | Triage | `registry.py`, `RegisteredModel`. | Pending independent review | Pending |
| P15 | Challenger model evaluation | PRESENT | NOT_STARTED | Triage | `registry.py`, `ModelCompareView`. | Pending independent review | Pending |
| P16 | Model comparison | PARTIAL | NOT_STARTED | Triage | `compare_champion_vs_challenger`. | Pending independent review | Pending |
| P17 | Model promotion | PRESENT | NOT_STARTED | Triage | `registry.py`, `ModelTransitionView`. | Pending independent review | Pending |
| P18 | Model deployment | PRESENT | NOT_STARTED | Triage | `RegisteredModel`, `NoirPredictPredictor`, `AnomalyDetector`. | Pending independent review | Pending |
| P19 | Model deactivation | PRESENT | NOT_STARTED | Triage | `registry.py`. | Pending independent review | Pending |
| P20 | Model quarantine | PRESENT | NOT_STARTED | Triage | `registry.py`, `monitoring.py`. | Pending independent review | Pending |
| P21 | Model rollback | PRESENT | NOT_STARTED | Triage | `registry.py`, `ModelRollbackView`. | Pending independent review | Pending |
| P22 | Model lifecycle audit trail | PRESENT | NOT_STARTED | Triage | `ModelPromotionEvent`. | Pending independent review | Pending |
| P23 | Model deployment history | PRESENT | NOT_STARTED | Triage | `ModelPromotionEvent`. | Pending independent review | Pending |
| P24 | Rejection of models that fail validation | PRESENT | NOT_STARTED | Triage | `registry.py`. | Pending independent review | Pending |
| P25 | Atomic model promotion | PRESENT | NOT_STARTED | Triage | Django `transaction.atomic`, `select_for_update`. | Pending independent review | Pending |
| P26 | Model artifact integrity verification | PRESENT | NOT_STARTED | P0 | `artifacts.py`, `detect_pipeline.py`. | Pending independent review | Pending |
| P27 | Safe concurrent deployment behavior | PARTIAL | NOT_STARTED | Triage | Django `select_for_update`, Postgres. | Pending independent review | Pending |
| P28 | Project-level model isolation | PRESENT | NOT_STARTED | Triage | `ProjectScopedView`, `get_project_with_permission`. | Pending independent review | Pending |
| P29 | Model registry CLI commands | PARTIAL | NOT_STARTED | Triage | `cli/cmd/ml_commands.go`. | Pending independent review | Pending |
| P30 | Model registry backend API | PRESENT | NOT_STARTED | Triage | `apps.ml_models.views`. | Pending independent review | Pending |
| P31 | Model registry frontend interface | BROKEN | NOT_STARTED | Triage | `ModelRegistryWorkspace.tsx`, `apiFetch`. | Pending independent review | Pending |
| Q01 | Runtime model inference monitoring | PARTIAL | NOT_STARTED | Triage | `ShadowPredictionRecord`, `ModelDriftReport`. | Pending independent review | Pending |
| Q02 | Model input distribution monitoring | PRESENT | NOT_STARTED | Triage | `ShadowPredictionRecord`, `drift.py`. | Pending independent review | Pending |
| Q03 | Data drift detection | PRESENT | NOT_STARTED | Triage | `drift.py`, `numpy`. | Pending independent review | Pending |
| Q04 | Feature drift detection | PRESENT | NOT_STARTED | Triage | `drift.py`, `monitoring.py`. | Pending independent review | Pending |
| Q05 | Prediction drift detection | NOT_PRESENT | NOT_STARTED | Triage | `monitoring.py`, `ShadowPredictionRecord`. | Pending independent review | Pending |
| Q06 | Model performance degradation detection | PARTIAL | NOT_STARTED | Triage | `monitoring.py`, `coordinator.py`, `ShadowPredictionRecord`. | Pending independent review | Pending |
| Q07 | Calibration degradation detection | PARTIAL | NOT_STARTED | Triage | `monitoring.py`, `baselines.py`. | Pending independent review | Pending |
| Q08 | Configurable monitoring thresholds | NOT_PRESENT | NOT_STARTED | Triage | `monitoring.py`, `AdaptivePolicy`. | Pending independent review | Pending |
| Q09 | Drift report generation | PRESENT | NOT_STARTED | Triage | `ModelDriftReport`. | Pending independent review | Pending |
| Q10 | Historical monitoring reports | PRESENT | NOT_STARTED | Triage | `ModelDriftReport`. | Pending independent review | Pending |
| Q11 | Monitoring CLI commands | PRESENT | NOT_STARTED | Triage | `cli/cmd/ml_commands.go`. | Pending independent review | Pending |
| Q12 | Monitoring API | PRESENT | NOT_STARTED | Triage | `ModelMonitoringView`, `ModelDetailView`. | Pending independent review | Pending |
| Q13 | Monitoring dashboard | NOT_PRESENT | NOT_STARTED | Triage | `ModelRegistryWorkspace.tsx`, `Recharts`. | Pending independent review | Pending |
| Q14 | Drift alert generation | PARTIAL | NOT_STARTED | Triage | `monitoring.py`, `accounts.Notification`. | Pending independent review | Pending |
| Q15 | Automatic model quarantine after degradation | PARTIAL | NOT_STARTED | Triage | `monitoring.py`, `registry.py`. | Pending independent review | Pending |
| Q16 | Safe fallback after model degradation | PRESENT | NOT_STARTED | Triage | `NoirPredictPredictor`, `AdaptiveDecisionArbiter`. | Pending independent review | Pending |
| Q17 | Automatic rollback policy | NOT_PRESENT | NOT_STARTED | Triage | `monitoring.py`, `rollback_to_version`. | Pending independent review | Pending |
| Q18 | Scheduled retraining | NOT_PRESENT | NOT_STARTED | Triage | `ModelTrainView`. | Pending independent review | Pending |
| Q19 | Drift-triggered retraining | NOT_PRESENT | NOT_STARTED | Triage | `monitoring.py`, `NoirPredictTrainer`. | Pending independent review | Pending |
| Q20 | Continuous learning from newly completed experiments | NOT_PRESENT | NOT_STARTED | Triage | `apps.telemetry`, `apps.ml_models`. | Pending independent review | Pending |
| Q21 | Human feedback incorporation | PARTIAL | NOT_STARTED | Triage | `AnomalyEvent`, `NoirDetectTrainer`. | Pending independent review | Pending |
| Q22 | Dataset refresh pipeline | NOT_PRESENT | NOT_STARTED | Triage | `LabDatasetBuilder`, `TelemetryDatasetExporter`. | Pending independent review | Pending |
| Q23 | Retraining validation gates | PARTIAL | NOT_STARTED | Triage | `registry.py`. | Pending independent review | Pending |
| Q24 | Champion-versus-challenger evaluation before replacement | PARTIAL | NOT_STARTED | Triage | `registry.py`. | Pending independent review | Pending |
| Q25 | Dedicated Noir-Learn component or equivalent functionality | NOT_PRESENT | NOT_STARTED | Triage | `apps.ml_models`, `apps.telemetry`, `apps.lab`. | Pending independent review | Pending |
| Q26 | Protection against uncontrolled self-modification | PRESENT | NOT_STARTED | Triage | `registry.py`, `CampaignSafetyEngine`. | Pending independent review | Pending |
| R01 | Inventory of all external AI providers | PRESENT | NOT_STARTED | Triage | None. | Pending independent review | Pending |
| R02 | Identification of all external LLM calls | PRESENT | NOT_STARTED | Triage | None. | Pending independent review | Pending |
| R03 | Identification of OpenAI API dependencies | PRESENT | NOT_STARTED | Triage | None. | Pending independent review | Pending |
| R04 | Local replacement for prediction-related LLM decisions | PRESENT | NOT_STARTED | Triage | `scikit-learn`, `numpy`. | Pending independent review | Pending |
| R05 | Local replacement for anomaly analysis decisions | PRESENT | NOT_STARTED | Triage | `scikit-learn`, `numpy`. | Pending independent review | Pending |
| R06 | Local replacement for diagnostic decisions | PARTIAL | NOT_STARTED | Triage | `chaos_reporting.py`, `intelligence/reporting.py`. | Pending independent review | Pending |
| R07 | Local replacement for experiment planning decisions | PARTIAL | NOT_STARTED | Triage | `templates.py`, `pr_selection.py`, `breakpoint_campaign.py`. | Pending independent review | Pending |
| R08 | Local alternative for regression generation | PARTIAL | NOT_STARTED | Triage | `intelligence.templates`, `regression_execution.py`. | Pending independent review | Pending |
| R09 | Local alternative for natural-language explanations | PRESENT | NOT_STARTED | Triage | `intelligence/reporting.py`. | Pending independent review | Pending |
| R10 | Offline inference | PRESENT | NOT_STARTED | Triage | `numpy`, local SQLite/Postgres. | Pending independent review | Pending |
| R11 | Offline training | PRESENT | NOT_STARTED | Triage | `scikit-learn`, `numpy`. | Pending independent review | Pending |
| R12 | Offline execution policy | PRESENT | NOT_STARTED | Triage | `NoirPolicyEngine`, `AdaptiveDecisionArbiter`. | Pending independent review | Pending |
| R13 | Functionality without external AI API credentials | PRESENT | NOT_STARTED | Triage | None. | Pending independent review | Pending |
| R14 | Functionality without network connectivity | PARTIAL | NOT_STARTED | Triage | Local Django server, Docker images. | Pending independent review | Pending |
| R15 | Optional provider abstraction | PARTIAL | NOT_STARTED | Triage | `apps.intelligence.interfaces`, `apps.ml_models`. | Pending independent review | Pending |
| R16 | Graceful external provider failure handling | PRESENT | NOT_STARTED | Triage | `DeterministicExecutionController`, `github.py`. | Pending independent review | Pending |
| R17 | Clear separation between locally powered and externally powered features | PRESENT | NOT_STARTED | Triage | None. | Pending independent review | Pending |
| R18 | Verification of whether Noir is genuinely independent of external AI services | PRESENT | NOT_STARTED | Triage | None. | Pending independent review | Pending |
| S01 | CLI command: `noir sync` | PRESENT | NOT_STARTED | Triage | `cli/internal/lynx`, `cli/internal/detector`, backend `/profile/`. | Pending independent review | Pending |
| S02 | CLI command: `noir test` | PARTIAL | NOT_STARTED | Triage | `cli/internal/detector`, `TestRunListCreateView`. | Pending independent review | Pending |
| S03 | CLI command: `noir regression` | PRESENT | NOT_STARTED | Triage | Git, `pytest`, backend `/pilot/` & `/telemetry/ingest/`. | Pending independent review | Pending |
| S04 | CLI command: `noir regression --ai-loop` | PARTIAL | NOT_STARTED | Triage | `LoopReview`, `DeterministicExecutionController`. | Pending independent review | Pending |
| S05 | CLI command: `noir recommend` | PRESENT | NOT_STARTED | Triage | Git, `noir.test-map.json`, `PullRequestTestSelectionView`. | Pending independent review | Pending |
| S06 | CLI command: `noir campaign` | PARTIAL | NOT_STARTED | Triage | `CampaignOrchestrator`, `pytest`, Git. | Pending independent review | Pending |
| S07 | CLI command: `noir policy inspect` | PRESENT | NOT_STARTED | Triage | `AdaptivePoliciesView`. | Pending independent review | Pending |
| S08 | CLI command: `noir policy simulate` | PRESENT | NOT_STARTED | Triage | `AdaptiveSimulateView`, `AdaptivePolicySimulator`. | Pending independent review | Pending |
| S09 | CLI command: `noir lab scenarios` | PRESENT | NOT_STARTED | Triage | `LabScenariosView`. | Pending independent review | Pending |
| S10 | CLI command: `noir lab run` | PRESENT | NOT_STARTED | Triage | `LabCampaignRunView`, `LabExperimentRunner`. | Pending independent review | Pending |
| S11 | CLI command: `noir lab breakpoint` | PARTIAL | NOT_STARTED | Triage | `LabBreakpointView`, `breakpoint_campaign.py`. | Pending independent review | Pending |
| S12 | CLI command: `noir lab dataset build` | PRESENT | NOT_STARTED | Triage | `LabDatasetsView`, `LabDatasetBuilder`. | Pending independent review | Pending |
| S13 | CLI command: `noir lab dataset export` | PRESENT | NOT_STARTED | Triage | `LabDatasetExportView`. | Pending independent review | Pending |
| S14 | CLI command: `noir model train` | PRESENT | NOT_STARTED | Triage | `ModelTrainView`. | Pending independent review | Pending |
| S15 | CLI command: `noir model list` | BROKEN | NOT_STARTED | Triage | `ModelListView`. | Pending independent review | Pending |
| S16 | CLI command: `noir model inspect` | PRESENT | NOT_STARTED | Triage | `ModelDetailView`. | Pending independent review | Pending |
| S17 | CLI command: `noir model approve` | PRESENT | NOT_STARTED | Triage | `ModelTransitionView`. | Pending independent review | Pending |
| S18 | CLI command: `noir model shadow` | PRESENT | NOT_STARTED | Triage | `ModelTransitionView`. | Pending independent review | Pending |
| S19 | CLI command: `noir model deploy` | PRESENT | NOT_STARTED | Triage | `ModelTransitionView`. | Pending independent review | Pending |
| S20 | CLI command: `noir model monitor` | PRESENT | NOT_STARTED | Triage | `ModelMonitoringView`. | Pending independent review | Pending |
| S21 | CLI command: `noir model compare` | PRESENT | NOT_STARTED | Triage | `ModelCompareView`. | Pending independent review | Pending |
| S22 | CLI command: `noir model quarantine` | PRESENT | NOT_STARTED | Triage | `ModelTransitionView`. | Pending independent review | Pending |
| S23 | CLI command: `noir model rollback` | PRESENT | NOT_STARTED | Triage | `ModelRollbackView`. | Pending independent review | Pending |
| S24 | CLI command: `noir anomaly list` | PRESENT | NOT_STARTED | Triage | `AnomalyListAssessView`. | Pending independent review | Pending |
| S25 | CLI command: `noir anomaly action` | PRESENT | NOT_STARTED | Triage | `AnomalyEventActionView`. | Pending independent review | Pending |
| S26 | CLI command: `noir lab dataset validate` (discovered) | PRESENT | NOT_STARTED | Triage | `LabDatasetValidateView`. | Pending independent review | Pending |
| S27 | CLI command: `noir lab report` (discovered) | PRESENT | NOT_STARTED | Triage | `LabDatasetsView`. | Pending independent review | Pending |
| S28 | CLI command: `noir fault` (`list&#124;containers&#124;inject&#124;listen`) (discovered) | PARTIAL | NOT_STARTED | Triage | Docker daemon, `iproute2`/`stress-ng`, backend `/faults/`. | Pending independent review | Pending |
| S29 | CLI command: `noir analyze` (discovered) | PRESENT | NOT_STARTED | Triage | `cli/internal/lynx`. | Pending independent review | Pending |
| S30 | CLI command: `noir scan` (discovered) | PRESENT | NOT_STARTED | Triage | `lynx`, `detector`. | Pending independent review | Pending |
| S31 | CLI command: `noir run` (discovered) | PARTIAL | NOT_STARTED | Triage | Docker daemon, backend `/stream-logs/` & `/test-runs/`. | Pending independent review | Pending |
| T01 | AI regression draft interface | PRESENT | NOT_STARTED | Triage | `RegressionDraftReview.tsx`, `RequirementsWorkspace.tsx`. | Pending independent review | Pending |
| T02 | Regression draft editing | PRESENT | NOT_STARTED | Triage | `TestDraftView.patch`. | Pending independent review | Pending |
| T03 | Human approval interface | PRESENT | NOT_STARTED | Triage | `RegressionPilotView`. | Pending independent review | Pending |
| T04 | AI failure analysis interface | PARTIAL | NOT_STARTED | Triage | `chaos_reporting.py`, `CaseHistory.tsx`. | Pending independent review | Pending |
| T05 | Run review history | PRESENT | NOT_STARTED | Triage | `IntelligenceEngineStatusView`, `RegressionPilotView`. | Pending independent review | Pending |
| T06 | Execution decision explanations | PRESENT | NOT_STARTED | Triage | `ExecutionDecision`, `AdaptiveDecisionRecord`. | Pending independent review | Pending |
| T07 | Failure probability visualization | PARTIAL | NOT_STARTED | Triage | `Recharts`, `ModelRegistryWorkspace.tsx`. | Pending independent review | Pending |
| T08 | Anomaly detection dashboard | PARTIAL | NOT_STARTED | Triage | `AnomalyWorkspace.tsx`. | Pending independent review | Pending |
| T09 | Anomaly event management | BROKEN | NOT_STARTED | Triage | `AnomalyEventActionView`, `AnomalyWorkspace.tsx`. | Pending independent review | Pending |
| T10 | Intelligent test recommendations | PRESENT | NOT_STARTED | Triage | `PullRequestTests.tsx`. | Pending independent review | Pending |
| T11 | Experiment recommendations | PRESENT | NOT_STARTED | Triage | `ExperimentRecommendationsView`, `FaultInjectionPanel.tsx`. | Pending independent review | Pending |
| T12 | Campaign creation and management | PARTIAL | NOT_STARTED | Triage | `CampaignWorkspace.tsx`, `apps.campaigns`. | Pending independent review | Pending |
| T13 | Campaign progress visualization | PRESENT | NOT_STARTED | Triage | `CampaignWorkspace.tsx`. | Pending independent review | Pending |
| T14 | Campaign evidence visualization | PRESENT | NOT_STARTED | Triage | `CampaignWorkspace.tsx`, `CampaignReport`. | Pending independent review | Pending |
| T15 | Breakpoint campaign visualization | NOT_PRESENT | NOT_STARTED | Triage | `LabBreakpointView`, `NoirLabWorkspace.tsx`. | Pending independent review | Pending |
| T16 | Combined fault visualization | NOT_PRESENT | NOT_STARTED | Triage | `Recharts`, `LabBreakpointView`. | Pending independent review | Pending |
| T17 | Dataset management interface | BROKEN | NOT_STARTED | Triage | `NoirLabWorkspace.tsx`, `TelemetryWorkspace.tsx`. | Pending independent review | Pending |
| T18 | Model training interface | BROKEN | NOT_STARTED | Triage | `ModelTrainView`, `ModelRegistryWorkspace.tsx`. | Pending independent review | Pending |
| T19 | Model registry interface | PARTIAL | NOT_STARTED | Triage | `ModelRegistryWorkspace.tsx`. | Pending independent review | Pending |
| T20 | Model evaluation dashboard | PARTIAL | NOT_STARTED | Triage | `ModelRegistryWorkspace.tsx`, `Recharts`. | Pending independent review | Pending |
| T21 | Model approval and deployment interface | BROKEN | NOT_STARTED | Triage | `ModelTransitionView`, `ModelRegistryWorkspace.tsx`. | Pending independent review | Pending |
| T22 | Drift monitoring interface | NOT_PRESENT | NOT_STARTED | Triage | `ModelMonitoringView`, `ModelRegistryWorkspace.tsx`. | Pending independent review | Pending |
| T23 | Model comparison interface | NOT_PRESENT | NOT_STARTED | Triage | `ModelCompareView`, `ModelRegistryWorkspace.tsx`. | Pending independent review | Pending |
| T24 | Model rollback and quarantine interface | BROKEN | NOT_STARTED | Triage | `ModelTransitionView`, `ModelRollbackView`, `ModelRegistryWorkspace.tsx`. | Pending independent review | Pending |
| T25 | Reliability intelligence dashboard | PARTIAL | NOT_STARTED | Triage | `ProjectAnalyticsPage.tsx`, `ProjectDetail.tsx`, `CompanyProjectDetail.tsx`. | Pending independent review | Pending |
| T26 | Loading, empty and error states | PARTIAL | NOT_STARTED | Triage | Frontend pages & components. | Pending independent review | Pending |
| T27 | Actual API connectivity instead of mock data | PARTIAL | NOT_STARTED | Triage | `frontend/src/pages/`. | Pending independent review | Pending |
| T28 | Project-specific access control | PRESENT | NOT_STARTED | Triage | `get_project_with_permission`, `ProtectedRoute.tsx`. | Pending independent review | Pending |
| U01 | Intelligence features operating against real applications | PARTIAL | NOT_STARTED | Triage | Docker, `cli`, `backend`. | Pending independent review | Pending |
| U02 | Dockerized application integration | PRESENT | NOT_STARTED | Triage | Docker Engine, `docker` CLI. | Pending independent review | Pending |
| U03 | Real network fault injection | PRESENT | NOT_STARTED | Triage | Docker daemon, Linux `iproute2` / `NET_ADMIN`. | Pending independent review | Pending |
| U04 | Real resource pressure injection | PRESENT | NOT_STARTED | Triage | Docker daemon, container utilities. | Pending independent review | Pending |
| U05 | Real dependency failure injection | NOT_PRESENT | NOT_STARTED | Triage | `cli/internal/faults/`, Docker. | Pending independent review | Pending |
| U06 | Real application telemetry collection | PARTIAL | NOT_STARTED | Triage | `cli/internal/telemetry`, `cli/internal/docker`. | Pending independent review | Pending |
| U07 | Actual latency measurement | PARTIAL | NOT_STARTED | Triage | `net/http`, `urllib`. | Pending independent review | Pending |
| U08 | Percentile-based latency measurements | PRESENT | NOT_STARTED | Triage | `MetricsAggregator`, `computeDistribution`. | Pending independent review | Pending |
| U09 | Traffic-window-based reliability analysis | PARTIAL | NOT_STARTED | Triage | `ObservationWindowRecord`. | Pending independent review | Pending |
| U10 | Application health monitoring | PARTIAL | NOT_STARTED | Triage | `ChaosProbe`. | Pending independent review | Pending |
| U11 | Integration with application observability systems | PARTIAL | NOT_STARTED | Triage | `otel.py`, `TelemetryIngestView`. | Pending independent review | Pending |
| U12 | Distributed tracing integration | PARTIAL | NOT_STARTED | Triage | `otel.py`, `StructuredLogEvent`. | Pending independent review | Pending |
| U13 | Metrics and logs correlation | PARTIAL | NOT_STARTED | Triage | `apps.telemetry`. | Pending independent review | Pending |
| U14 | Git repository integration | PARTIAL | NOT_STARTED | Triage | `git` binary. | Pending independent review | Pending |
| U15 | Pull request integration | NOT_PRESENT | NOT_STARTED | Triage | GitHub API. | Pending independent review | Pending |
| U16 | CI/CD reliability gates | PARTIAL | NOT_STARTED | Triage | `.github/workflows/verify.yml`. | Pending independent review | Pending |
| U17 | Automated regression execution in CI | PARTIAL | NOT_STARTED | Triage | `cli/internal/auth`, `apps.accounts`. | Pending independent review | Pending |
| U18 | Intelligent test selection in CI | NOT_PRESENT | NOT_STARTED | Triage | `recommend.go`, `auth/storage.go`. | Pending independent review | Pending |
| U19 | Background experiment execution | PARTIAL | NOT_STARTED | Triage | Django / Daphne, CLI daemon workers. | Pending independent review | Pending |
| U20 | Concurrent campaign management | PRESENT | NOT_STARTED | Triage | `CampaignOrchestrator`, Postgres. | Pending independent review | Pending |
| U21 | Persistent job state | PRESENT | NOT_STARTED | Triage | Django DB. | Pending independent review | Pending |
| U22 | Recovery from interrupted executions | PRESENT | NOT_STARTED | Triage | `CampaignOrchestrator`, `ActiveFaultLease`. | Pending independent review | Pending |
| U23 | Multi-project isolation | PRESENT | NOT_STARTED | Triage | `get_project_with_permission`. | Pending independent review | Pending |
| U24 | Real-world benchmarking | NOT_PRESENT | NOT_STARTED | Triage | Dockerized real target services. | Pending independent review | Pending |
| U25 | Validation against multiple application architectures | PARTIAL | NOT_STARTED | Triage | `cli/internal/lynx`, `regression_execution.py`. | Pending independent review | Pending |
| V01 | Authentication enforcement | PARTIAL | NOT_STARTED | P0 | `SimpleJWT`, `accounts/views.py`. | Pending independent review | Pending |
| V02 | Project-level authorization | PRESENT | NOT_STARTED | Triage | `get_project_with_permission`. | Pending independent review | Pending |
| V03 | Role-based access control | PARTIAL | NOT_STARTED | P0 | `apps.accounts`, `apps.users`. | Pending independent review | Pending |
| V04 | AI credential protection | PRESENT | NOT_STARTED | Triage | `redact_sensitive`. | Pending independent review | Pending |
| V05 | Sensitive log redaction | PARTIAL | NOT_STARTED | Triage | `redact_sensitive`. | Pending independent review | Pending |
| V06 | Prompt injection protection | PRESENT | NOT_STARTED | Triage | Deterministic templates. | Pending independent review | Pending |
| V07 | Structured AI output validation | PRESENT | NOT_STARTED | Triage | `DraftContent`, `validate_prediction_response`. | Pending independent review | Pending |
| V08 | Generated code sandboxing | PARTIAL | NOT_STARTED | P0 | Docker. | Pending independent review | Pending |
| V09 | Protection against arbitrary command execution | PARTIAL | NOT_STARTED | Triage | SHA-256 verification, `Mapping`. | Pending independent review | Pending |
| V10 | Human approval before executing generated tests | PRESENT | NOT_STARTED | Triage | `ApprovedRegressionTest`, SHA-256 digest. | Pending independent review | Pending |
| V11 | Human approval before dangerous experiments | PARTIAL | NOT_STARTED | Triage | `CampaignSafetyEngine`. | Pending independent review | Pending |
| V12 | Fault intensity limits | PRESENT | NOT_STARTED | Triage | `CampaignSafetyEngine`, serializers. | Pending independent review | Pending |
| V13 | Fault duration limits | PRESENT | NOT_STARTED | Triage | Serializers, `CampaignSafetyEngine`. | Pending independent review | Pending |
| V14 | Campaign execution limits | PRESENT | NOT_STARTED | Triage | `ExecutionBudgetManager`, `CampaignSafetyEngine`. | Pending independent review | Pending |
| V15 | Emergency cancellation | PRESENT | NOT_STARTED | Triage | `CampaignOrchestrator`, `ProjectFaultCancelAPIView`. | Pending independent review | Pending |
| V16 | Automatic fault cleanup | PRESENT | NOT_STARTED | Triage | `ActiveFaultLease`, Docker CLI. | Pending independent review | Pending |
| V17 | Automatic recovery checks | PRESENT | NOT_STARTED | Triage | `experiment.go`, `breakpoint_campaign.py`. | Pending independent review | Pending |
| V18 | Model deployment approval gates | PRESENT | NOT_STARTED | Triage | `registry.py`. | Pending independent review | Pending |
| V19 | Audit logs | PRESENT | NOT_STARTED | Triage | Django ORM. | Pending independent review | Pending |
| V20 | AI decision traceability | PRESENT | NOT_STARTED | Triage | `ExecutionDecision`, `AdaptiveDecisionRecord`. | Pending independent review | Pending |
| V21 | Model artifact security | PARTIAL | NOT_STARTED | P0 | `artifacts.py`, `detect_pipeline.py`. | Pending independent review | Pending |
| V22 | Dataset privacy protection | PARTIAL | NOT_STARTED | Triage | `telemetry/contracts.py`, `AdminManageUsers.tsx`. | Pending independent review | Pending |
| V23 | Cross-project data leakage prevention | PRESENT | NOT_STARTED | Triage | `ProjectScopedView`, `get_project_with_permission`. | Pending independent review | Pending |
| V24 | External provider timeout handling | PRESENT | NOT_STARTED | Triage | `requests`, Go `net/http`. | Pending independent review | Pending |
| V25 | Rate limiting | PARTIAL | NOT_STARTED | Triage | DRF Throttling. | Pending independent review | Pending |
| V26 | Inference failure handling | PRESENT | NOT_STARTED | Triage | `DeterministicExecutionController`, `CampaignOrchestrator`. | Pending independent review | Pending |
| V27 | Safe deterministic fallback | PRESENT | NOT_STARTED | Triage | `NoirPolicyEngine`, `AdaptiveDecisionArbiter`. | Pending independent review | Pending |
| V28 | Protection against unsafe autonomous actions | PRESENT | NOT_STARTED | Triage | `CampaignSafetyEngine`, `NoirPolicyEngine`. | Pending independent review | Pending |
| W01 | Automated regression generation tests | PRESENT | NOT_STARTED | Triage | Django `APITestCase`. | Pending independent review | Pending |
| W02 | AI analysis tests | PRESENT | NOT_STARTED | Triage | Django `APITestCase`. | Pending independent review | Pending |
| W03 | Adaptive loop tests | PRESENT | NOT_STARTED | Triage | Django test runner, `go test`. | Pending independent review | Pending |
| W04 | Noir-Predict tests | PRESENT | NOT_STARTED | Triage | `ml_models/tests.py`. | Pending independent review | Pending |
| W05 | Noir-Detect tests | PRESENT | NOT_STARTED | Triage | `ml_models/tests.py`. | Pending independent review | Pending |
| W06 | Noir-Diagnose tests | NOT_PRESENT | NOT_STARTED | Triage | `Noir-Diagnose`. | Pending independent review | Pending |
| W07 | Noir-Plan tests | PARTIAL | NOT_STARTED | Triage | `test_ai_recommendations.py`. | Pending independent review | Pending |
| W08 | Breakpoint search tests | PRESENT | NOT_STARTED | Triage | `lab/tests.py`, `cli/cmd/intelligence_phases_test.go`. | Pending independent review | Pending |
| W09 | Combined fault attribution tests | PRESENT | NOT_STARTED | Triage | `lab/tests.py`. | Pending independent review | Pending |
| W10 | Autonomous campaign tests | PRESENT | NOT_STARTED | Triage | `campaigns/tests.py`. | Pending independent review | Pending |
| W11 | Dataset pipeline tests | PRESENT | NOT_STARTED | Triage | `lab/tests.py`, `telemetry/tests.py`. | Pending independent review | Pending |
| W12 | Model registry tests | PRESENT | NOT_STARTED | Triage | `ml_models/tests.py`. | Pending independent review | Pending |
| W13 | Model governance tests | PRESENT | NOT_STARTED | Triage | `ml_models/tests.py`. | Pending independent review | Pending |
| W14 | Drift monitoring tests | PRESENT | NOT_STARTED | Triage | `ml_models/tests.py`. | Pending independent review | Pending |
| W15 | Model rollback tests | PRESENT | NOT_STARTED | Triage | `ml_models/tests.py`. | Pending independent review | Pending |
| W16 | Security and authorization tests | PARTIAL | NOT_STARTED | Triage | `accounts/tests.py`, `users/tests.py`. | Pending independent review | Pending |
| W17 | CLI integration tests | PARTIAL | NOT_STARTED | Triage | `go test`, `httptest`. | Pending independent review | Pending |
| W18 | Frontend integration tests | NOT_PRESENT | NOT_STARTED | Triage | `frontend/package.json`. | Pending independent review | Pending |
| W19 | End-to-end workflow tests | PARTIAL | NOT_STARTED | Triage | `selenium`, `geckodriver`/`chromedriver`. | Pending independent review | Pending |
| W20 | Performance benchmarks | PARTIAL | NOT_STARTED | Triage | `pytest-benchmark` or custom benchmark script. | Pending independent review | Pending |
| W21 | ML inference latency benchmarks | NOT_PRESENT | NOT_STARTED | Triage | `ml_models/tests.py`. | Pending independent review | Pending |
| W22 | Model accuracy and quality benchmarks | PARTIAL | NOT_STARTED | Triage | `ml_models/tests.py`, `LabDatasetVersion`. | Pending independent review | Pending |
| W23 | Adaptive versus fixed execution benchmarks | PARTIAL | NOT_STARTED | Triage | `AdaptivePolicySimulator`. | Pending independent review | Pending |
| W24 | Search efficiency benchmarks | NOT_PRESENT | NOT_STARTED | Triage | `breakpoint_campaign.py`. | Pending independent review | Pending |
| W25 | Fault detection coverage benchmarks | NOT_PRESENT | NOT_STARTED | Triage | `LabExperimentRunner`, `AnomalyDetector`. | Pending independent review | Pending |
| W26 | Failure discovery efficiency benchmarks | NOT_PRESENT | NOT_STARTED | Triage | `pr_selection.py`, `templates.py`, `strategies.py`. | Pending independent review | Pending |
| W27 | Synthetic versus real-world evaluation | NOT_PRESENT | NOT_STARTED | Triage | `NoirPredictPredictor`, `AnomalyDetector`, `TelemetryDatasetExport`. | Pending independent review | Pending |
| W28 | Reproducible benchmark execution | PARTIAL | NOT_STARTED | Triage | `LabExperimentRunner`, `ml_models`. | Pending independent review | Pending |
| W29 | CI-integrated automated verification | PARTIAL | NOT_STARTED | Triage | GitHub Actions. | Pending independent review | Pending |
| X001 | Lynx static architecture & tech-stack intelligence profiler | PRESENT | NOT_STARTED | Triage | Go stdlib. | Pending independent review | Pending |
| X002 | Cross-experiment collective chaos synthesis & outlier detection | PRESENT | NOT_STARTED | Triage | `FaultInjection`, `chaos_reporting.py`. | Pending independent review | Pending |
| X003 | Sample-gated statistical measurement & RTO boundary engine | PRESENT | NOT_STARTED | Triage | `cli/internal/faults`, `chaos_reporting.py`. | Pending independent review | Pending |
| X004 | Time-uniform alpha-spending binomial safety bound (`STATISTICAL_ADAPTIVE`) | PRESENT | NOT_STARTED | Triage | `math`, `AdaptivePolicy`. | Pending independent review | Pending |
| X005 | Beta-Binomial & Rule-Based predictive baselines (`ml_models/baselines.py`) | PRESENT | NOT_STARTED | Triage | `numpy`, `scikit-learn.metrics`. | Pending independent review | Pending |
| X006 | Unseen-variant zero-shot generalization evaluator | PRESENT | NOT_STARTED | Triage | `LabDatasetBuilder`, `NoirPredictTrainer`. | Pending independent review | Pending |
| X007 | Pure-NumPy sklearn-free JSON IsolationForest & Platt inference engine | PRESENT | NOT_STARTED | Triage | `numpy`, `hashlib`. | Pending independent review | Pending |
| X008 | Deterministic local requirement behavior decomposition (`requirements.py` + `templates.py`) | PRESENT | NOT_STARTED | Triage | `TestRequirement`, `templates.py`. | Pending independent review | Pending |
| X009 | JUnit XML security-hardened case-history & series/attempt deduplication | PRESENT | NOT_STARTED | Triage | `xml.etree.ElementTree`, `TestCaseResult`. | Pending independent review | Pending |
| X010 | Context-aware telemetry baseline comparison (`TelemetryBaseline` & `BaselineComparison`) | PRESENT | NOT_STARTED | Triage | `TelemetryBaseline`, `BaselineComparison`. | Pending independent review | Pending |
| X011 | Automated Docker container & Compose topology discovery (`docker_detector.go`) | PRESENT | NOT_STARTED | Triage | `gopkg.in/yaml.v3`, `docker ps`. | Pending independent review | Pending |
| X012 | Bounded thread-safe telemetry ring buffer (`cli/internal/telemetry.BoundedBuffer`) | PRESENT | NOT_STARTED | Triage | Go `sync.Mutex`. | Pending independent review | Pending |

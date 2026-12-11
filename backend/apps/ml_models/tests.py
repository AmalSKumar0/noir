"""Comprehensive tests and real Noir Lab experiments covering Phases 11, 12, 13, and 14."""

import numpy as np
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase
from sklearn.ensemble import IsolationForest

from apps.intelligence.contracts import DecisionAction, SafetyStatus
from apps.lab.dataset_builder import LabDatasetBuilder
from apps.lab.runner import LabExperimentRunner
from apps.ml_models.adaptive_engine import AdaptiveDecisionArbiter
from apps.ml_models.artifacts import export_isolation_forest_json, score_isolation_forest_json
from apps.ml_models.detect_pipeline import AnomalyDetector, NoirDetectTrainer
from apps.ml_models.models import (
    AdaptivePolicy,
    AnomalyEvent,
    ModelDriftReport,
    RegisteredModel,
    ShadowPredictionRecord,
)
from apps.ml_models.monitoring import evaluate_model_monitoring
from apps.ml_models.predict_pipeline import (
    NoirPredictPredictor,
    NoirPredictTrainer,
    NoirPredictTrainingError,
)
from apps.ml_models.registry import (
    ModelLifecycleError,
    compare_champion_vs_challenger,
    rollback_to_version,
    transition_model_state,
)
from apps.ml_models.simulator import AdaptivePolicySimulator
from apps.ml_models.statistical_evidence import evaluate_statistical_evidence
from apps.projects.models import Project

User = get_user_model()


@override_settings(SECURE_SSL_REDIRECT=False)
class IntelligencePhases11To14Tests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="mlowner",
            email="mlowner@example.com",
            password="StrongPassword123!",
        )
        self.other = User.objects.create_user(
            username="mlother",
            email="mlother@example.com",
            password="StrongPassword123!",
        )
        self.project = Project.objects.create(
            title="noir-ml-project",
            description="Noir ML validation project",
            architecture="microservice",
            owner=self.owner,
        )
        self.client.force_authenticate(user=self.owner)

    def _build_real_lab_dataset(self):
        LabExperimentRunner().execute_matrix(
            project=self.project,
            user=self.owner,
            variants=[
                "healthy_v1",
                "defective_no_fallback",
                "defective_memory_leak",
                "defective_intermittent_timeout",
                "defective_incomplete_recovery",
            ],
            scenarios=[
                "cache_unavailable",
                "network_packet_loss",
                "db_connection_interruption",
                "resource_memory_pressure",
            ],
            attempts_per_sequence=4,
            requests_per_attempt=5,
            seed=202,
            environment="lab-local",
        )
        return LabDatasetBuilder().build_dataset(
            project=self.project,
            user=self.owner,
            name="phases-11-14-lab-dataset",
            environment="lab-local",
            seed=202,
            unseen_variant="defective_incomplete_recovery",
        )

    def test_isolation_forest_json_scoring_matches_sklearn(self):
        rng = np.random.RandomState(42)
        x_train = rng.normal(0.0, 1.0, size=(60, 4))
        x_eval = np.vstack([x_train[:5], np.array([[6.0, 6.0, 6.0, 6.0]])])

        clf = IsolationForest(n_estimators=25, max_samples=32, random_state=42)
        clf.fit(x_train)
        sklearn_scores = -clf.score_samples(x_eval)

        art = export_isolation_forest_json(clf, ["f0", "f1", "f2", "f3"], {}, threshold_score=0.6)
        json_scores = score_isolation_forest_json(art, x_eval)

        self.assertTrue(np.allclose(sklearn_scores, json_scores, atol=1e-6))

    def test_statistical_evidence_rejects_stateful_or_insufficient_sequences(self):
        # Must reject early stop if attempts are stateful/dependent
        stateful = evaluate_statistical_evidence(
            consecutive_passes=10,
            failures_observed=0,
            remaining_budget=2,
            max_attempts=12,
            min_attempts=3,
            attempts_independent=False,
        )
        self.assertFalse(stateful.eligible_for_early_stop)

        # Must reject after observing any failure
        after_fail = evaluate_statistical_evidence(
            consecutive_passes=8,
            failures_observed=1,
            remaining_budget=2,
            max_attempts=10,
            min_attempts=3,
            attempts_independent=True,
        )
        self.assertFalse(after_fail.eligible_for_early_stop)

        # Independent streak meeting confidence threshold can stop safely
        indep = evaluate_statistical_evidence(
            consecutive_passes=15,
            failures_observed=0,
            remaining_budget=2,
            max_attempts=20,
            min_attempts=3,
            confidence_level=0.90,
            max_acceptable_failure_risk=0.35,
            remaining_budget_risk_threshold=0.60,
            attempts_independent=True,
        )
        self.assertTrue(indep.eligible_for_early_stop)

    def test_adaptive_arbiter_never_overrides_safety_or_failure(self):
        policy = AdaptivePolicy.objects.create(
            project=self.project,
            created_by=self.owner,
            name="strict-policy",
            mode=AdaptivePolicy.Mode.STATISTICAL_ADAPTIVE,
            rollout_stage=AdaptivePolicy.RolloutStage.APPROVED_OPERATIONAL,
            confidence_level=0.85,
            max_acceptable_failure_risk=0.45,
            remaining_budget_risk_threshold=0.75,
            min_attempts_before_early_stop=2,
            require_state_reset_for_early_stop=False,
        )
        arbiter = AdaptiveDecisionArbiter()

        # Assertion failure must stop with STOP_FAILURE regardless of policy
        fail_res = arbiter.decide(
            project=self.project,
            execution_outcome="failed",
            attempt_number=4,
            max_attempts=10,
            consecutive_passes=0,
            failures_observed=1,
            policy=policy,
        )
        self.assertEqual(fail_res["final_action"], DecisionAction.STOP_FAILURE)

        # Safety violation must stop immediately
        unsafe_res = arbiter.decide(
            project=self.project,
            execution_outcome="passed",
            attempt_number=2,
            max_attempts=10,
            consecutive_passes=2,
            failures_observed=0,
            safety_status=SafetyStatus.VIOLATED,
            policy=policy,
        )
        self.assertEqual(unsafe_res["final_action"], DecisionAction.STOP_UNSAFE)

    def test_end_to_end_real_lab_phases_11_to_14_pipeline(self):
        dataset = self._build_real_lab_dataset()
        self.assertTrue(dataset.leakage_check_passed)
        self.assertEqual(dataset.record_count, 80)

        # Phase 11: Train real LogisticRegression on Noir Lab dataset
        trainer = NoirPredictTrainer()
        model_v1 = trainer.train_from_dataset(
            project=self.project,
            user=self.owner,
            dataset=dataset,
            name="noir-predict-core",
        )
        self.assertEqual(model_v1.capability, "Noir-Predict")
        self.assertIsNotNone(model_v1.test_metrics["brier_score"])
        self.assertIn("constant_prevalence", model_v1.baseline_metrics)
        self.assertIn("historical_frequency", model_v1.baseline_metrics)
        self.assertIn("rule_based", model_v1.baseline_metrics)
        self.assertTrue(model_v1.artifact_sha256)

        # Print observed Phase 11 evaluation numbers for honest reporting
        print(
            "\n[Phase 11 Noir-Predict Real Lab Eval]",
            "dataset_records=", dataset.record_count,
            "train=", model_v1.training_config["train_samples"],
            "val=", model_v1.training_config["validation_samples"],
            "cal=", model_v1.training_config["calibration_samples"],
            "test=", model_v1.training_config["test_samples"],
            "unseen_variant=", model_v1.training_config["unseen_variant_samples"],
            "test_metrics=", model_v1.test_metrics,
            "constant_baseline_brier=", model_v1.baseline_metrics["constant_prevalence"]["brier_score"],
            "unseen_metrics=", model_v1.unseen_variant_metrics,
        )

        # Phase 12: Lifecycle transitions, tamper detection, champion-challenger, deployment, rollback, monitoring
        if model_v1.lifecycle_state == RegisteredModel.LifecycleState.VALIDATION_FAILED:
            # Verify invalid transition directly to APPROVED is blocked
            with self.assertRaises(ModelLifecycleError):
                transition_model_state(model_v1.pk, RegisteredModel.LifecycleState.APPROVED, actor=self.owner)
            # Mark validated explicitly only if needed? No — keep test honest if it validated!
        else:
            transition_model_state(model_v1.pk, RegisteredModel.LifecycleState.APPROVED, actor=self.owner)
            transition_model_state(model_v1.pk, RegisteredModel.LifecycleState.SHADOW_DEPLOYED, actor=self.owner)

            predictor = NoirPredictPredictor()
            # Shadow prediction + schema mismatch test
            pred_ok = predictor.predict(
                project=self.project,
                features={"attempt_number": 2.0, "current_error_rate_percent": 50.0, "current_mean_latency_ms": 140.0},
                model=model_v1,
                allow_shadow_models=True,
                record_shadow=True,
            )
            self.assertEqual(pred_ok["status"], ShadowPredictionRecord.AvailabilityState.AVAILABLE)
            self.assertIsNotNone(pred_ok["calibrated_probability"])

            mismatch = predictor.predict(
                project=self.project,
                features={"attempt_number": 2.0},
                model=model_v1,
                feature_schema_version="99.0.0",
            )
            self.assertEqual(mismatch["status"], ShadowPredictionRecord.AvailabilityState.FEATURE_SCHEMA_MISMATCH)

            # Promote to ACTIVE champion, then train v2 challenger and test rollback
            transition_model_state(model_v1.pk, RegisteredModel.LifecycleState.ACTIVE, actor=self.owner)
            model_v2 = trainer.train_from_dataset(
                project=self.project,
                user=self.owner,
                dataset=dataset,
                name="noir-predict-core",
            )
            cmp_res = compare_champion_vs_challenger(self.project, challenger=model_v2, champion=model_v1)
            self.assertTrue(cmp_res["has_champion"])

            transition_model_state(model_v2.pk, RegisteredModel.LifecycleState.APPROVED, actor=self.owner)
            transition_model_state(model_v2.pk, RegisteredModel.LifecycleState.ACTIVE, actor=self.owner)
            model_v1.refresh_from_db()
            self.assertEqual(model_v1.lifecycle_state, RegisteredModel.LifecycleState.DEPRECATED)

            # Roll back cleanly to v1
            rolled = rollback_to_version(
                project=self.project,
                capability="Noir-Predict",
                target_model_id=model_v1.pk,
                actor=self.owner,
            )
            self.assertEqual(rolled.pk, model_v1.pk)
            self.assertTrue(rolled.is_champion)

            # Generate additional shadow samples with shifted feature distribution and run PSI/KS monitor
            for idx in range(6):
                predictor.predict(
                    project=self.project,
                    features={
                        "attempt_number": 3.0,
                        "current_mean_latency_ms": 850.0 + idx * 40.0,
                        "current_error_rate_percent": 75.0,
                        "current_timeout_count": 4.0,
                    },
                    model=model_v1,
                    record_shadow=True,
                )
            drift_report = evaluate_model_monitoring(self.project, model_v1)
            self.assertIsInstance(drift_report, ModelDriftReport)
            self.assertGreater(drift_report.sample_count, 5)
            print("[Phase 12 Monitoring]", "max_psi=", drift_report.max_psi, "alert=", drift_report.alert_level)

        # Phase 13: Offline simulation across real sequences via API
        sim_resp = self.client.post(
            f"/api/project/{self.project.id}/ml/policies/simulate/",
            {"dataset_id": dataset.pk, "mode": AdaptivePolicy.Mode.STATISTICAL_ADAPTIVE},
            format="json",
        )
        self.assertEqual(sim_resp.status_code, status.HTTP_201_CREATED)
        print("[Phase 13 Offline Simulation]", sim_resp.data)

        # Phase 14: Noir-Detect IsolationForest training + memory leak detection via REST API
        det_resp = self.client.post(
            f"/api/project/{self.project.id}/ml/models/train/",
            {"capability": "Noir-Detect", "dataset_id": dataset.pk},
            format="json",
        )
        self.assertEqual(det_resp.status_code, status.HTTP_201_CREATED, det_resp.data)
        print("[Phase 14 Noir-Detect Calibrated Metrics]", det_resp.data["model"]["calibration_metrics"])

        # Expected normal sample should produce low severity
        normal_assess = self.client.post(
            f"/api/project/{self.project.id}/ml/anomalies/",
            {
                "test_id": "lab::cache_unavailable",
                "environment": "lab-local",
                "workload_profile": "steady",
                "fault_type": "cache_unavailability",
                "fault_expected": False,
                "features": {
                    "current_mean_latency_ms": 12.0,
                    "current_error_rate_percent": 0.0,
                    "current_timeout_count": 0.0,
                    "target_memory_mb": 42.0,
                    "recovery_duration_s": 0.05,
                    "current_throughput_rps": 100.0,
                },
            },
            format="json",
        )
        self.assertEqual(normal_assess.status_code, status.HTTP_200_OK)

        # Unexpected memory leak / huge latency anomaly should trigger AnomalyEvent
        anom_assess = self.client.post(
            f"/api/project/{self.project.id}/ml/anomalies/",
            {
                "test_id": "lab::resource_memory_pressure",
                "environment": "lab-local",
                "workload_profile": "steady",
                "fault_type": "memory_stress",
                "fault_expected": False,
                "features": {
                    "current_mean_latency_ms": 1400.0,
                    "current_error_rate_percent": 65.0,
                    "current_timeout_count": 5.0,
                    "target_memory_mb": 420.0,
                    "memory_growth_mb": 38.0,
                    "recovery_duration_s": 4.5,
                    "current_throughput_rps": 3.0,
                },
            },
            format="json",
        )
        self.assertEqual(anom_assess.status_code, status.HTTP_200_OK)
        self.assertTrue(anom_assess.data["anomaly_detected"])
        ev_id = anom_assess.data["event_id"]
        self.assertIsNotNone(ev_id)

        ack_resp = self.client.post(
            f"/api/project/{self.project.id}/ml/anomalies/{ev_id}/action/",
            {"action": "acknowledge"},
            format="json",
        )
        self.assertEqual(ack_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(ack_resp.data["status"], AnomalyEvent.Status.ACKNOWLEDGED)

        # Cross-project access isolation check
        self.client.force_authenticate(user=self.other)
        forbidden = self.client.get(f"/api/project/{self.project.id}/ml/models/")
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)

    def test_quarantined_model_cannot_be_redeployed_or_rolled_back(self):
        m = RegisteredModel.objects.create(
            project=self.project,
            created_by=self.owner,
            capability="Noir-Predict",
            name="bad-model",
            version=1,
            lifecycle_state=RegisteredModel.LifecycleState.VALIDATED,
            artifact_json={},
            artifact_sha256="",
        )
        transition_model_state(m.pk, RegisteredModel.LifecycleState.QUARANTINED, actor=self.owner, reason="Drift")
        with self.assertRaises(ModelLifecycleError):
            rollback_to_version(self.project, "Noir-Predict", target_model_id=m.pk, actor=self.owner)
        with self.assertRaises(ModelLifecycleError):
            transition_model_state(m.pk, RegisteredModel.LifecycleState.ACTIVE, actor=self.owner)

    def test_noir_detect_isolates_error_rate_when_normal_has_zero_variance(self):
        from apps.lab.models import LabDatasetVersion

        records = []
        train_ids = []
        cal_ids = []
        for idx in range(1, 13):
            rid = idx
            train_ids.append(rid)
            records.append({
                "lab_run_id": rid,
                "scenario_id": "db_connection_interruption",
                "workload_profile": "steady",
                "labels": {"anomaly_label": "normal"},
                "features": {
                    "fault_type": "database_unavailability",
                    "current_mean_latency_ms": 3.0 + (idx % 3) * 0.2,
                    "current_error_rate_percent": 0.0,
                    "current_timeout_count": 0.0,
                    "target_memory_mb": 3.0 + idx * 0.05,
                    "recovery_duration_s": 0.05,
                    "current_throughput_rps": 100.0,
                },
            })
        for idx in range(13, 17):
            rid = idx
            cal_ids.append(rid)
            records.append({
                "lab_run_id": rid,
                "scenario_id": "db_connection_interruption",
                "workload_profile": "steady",
                "labels": {"anomaly_label": "normal"},
                "features": {
                    "fault_type": "database_unavailability",
                    "current_mean_latency_ms": 3.1,
                    "current_error_rate_percent": 0.0,
                    "current_timeout_count": 0.0,
                    "target_memory_mb": 3.2,
                    "recovery_duration_s": 0.05,
                    "current_throughput_rps": 100.0,
                },
            })
        for idx in range(17, 21):
            rid = idx
            cal_ids.append(rid)
            records.append({
                "lab_run_id": rid,
                "scenario_id": "db_connection_interruption",
                "workload_profile": "steady",
                "labels": {"anomaly_label": "abnormal"},
                "features": {
                    "fault_type": "database_unavailability",
                    "current_mean_latency_ms": 3.1,
                    "current_error_rate_percent": 100.0,
                    "current_timeout_count": 0.0,
                    "target_memory_mb": 3.2,
                    "recovery_duration_s": 0.05,
                    "current_throughput_rps": 100.0,
                },
            })
        # Independent test observations include one labelled anomaly with normal symptoms.
        # That observation must reduce measured recall on the test partition only.
        test_ids = list(range(21, 26))
        for rid in test_ids:
            abnormal = rid != 21
            template = records[16] if rid >= 23 else records[12]
            records.append({**template, "lab_run_id": rid,
                            "labels": {"anomaly_label": "abnormal" if abnormal else "normal"},
                            "features": {**template["features"], "current_mean_latency_ms": 3.1}})
        ds = LabDatasetVersion.objects.create(
            project=self.project,
            created_by=self.owner,
            name="zero-var-detect",
            version=1,
            partitions={"train": train_ids, "calibration": cal_ids, "validation": [], "test": test_ids},
            records=records,
            record_count=len(records),
            leakage_check_passed=True,
        )
        res = NoirDetectTrainer().train_from_dataset(self.project, self.owner, ds, name="detect-zero-var")
        model = res["model"]
        self.assertEqual(model.lifecycle_state, RegisteredModel.LifecycleState.VALIDATED, (model.calibration_metrics, model.test_metrics))
        self.assertEqual(model.test_metrics["detection_recall"], 0.75)
        self.assertEqual(model.test_metrics["confusion_matrix"], {"tp": 3, "fn": 1, "tn": 1, "fp": 0})
        self.assertEqual(model.calibration_metrics["calibration_detection_recall"], 1.0)

    def test_critical_monitoring_report_causes_recorded_abstention(self):
        model = RegisteredModel.objects.create(project=self.project, name="drifted", version=1,
                                               lifecycle_state=RegisteredModel.LifecycleState.ACTIVE)
        ModelDriftReport.objects.create(project=self.project, registered_model=model, alert_level="critical")
        result = NoirPredictPredictor().predict(self.project, {"attempt_number": 3}, model=model, record_shadow=True)
        self.assertIsNone(result["calibrated_probability"])
        self.assertIn("critical drift", result["reason"])
        self.assertEqual(ShadowPredictionRecord.objects.get(registered_model=model).status, result["status"])

    def test_rejected_artifacts_abstain_and_preserve_statistical_findings(self):
        from apps.ml_models.artifacts import compute_artifact_sha256
        for capability in ("Noir-Detect", "Noir-Predict"):
            model = RegisteredModel.objects.create(
                project=self.project, name="integrity", version=1, capability=capability,
                lifecycle_state=RegisteredModel.LifecycleState.ACTIVE,
                artifact_json={"schema": "incompatible"}, artifact_sha256="0" * 64)
            for digest in ("0" * 64, compute_artifact_sha256(model.artifact_json)):
                model.artifact_sha256 = digest
                model.save()
                if capability == "Noir-Detect":
                    result = AnomalyDetector().assess(self.project, "test", "dev", {"memory_growth_mb": 40})
                    self.assertIsNone(result["model_version"])
                    self.assertTrue(result["anomaly_detected"])
                    self.assertIsNotNone(result["explanation"]["fallback_reason"])
                else:
                    result = NoirPredictPredictor().predict(self.project, {}, model=model)
                    self.assertIsNone(result["calibrated_probability"])


    def test_training_rejects_unknown_capability(self):
        self.client.force_authenticate(self.owner)
        resp = self.client.post(f"/api/project/{self.project.pk}/ml/models/train/", {"capability": "invalid"}, format="json")
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(RegisteredModel.objects.exists())

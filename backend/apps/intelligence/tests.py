import uuid
from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.intelligence.contracts import (
    Capability,
    ContractValidationError,
    DecisionAction,
    ExecutionObservation,
    FaultConfigurationContract,
    PredictionRequest,
    PredictionResponse,
    SafetyStatus,
    TelemetrySnapshot,
    ValidationStatus,
)
from apps.intelligence.controller import DeterministicExecutionController
from apps.intelligence.interfaces import (
    BaselineFeatureExtractor,
    DeterministicUnavailableProvider,
    IntelligenceProvider,
    IntelligenceProviderRegistry,
)
from apps.intelligence.models import ExecutionDecision
from apps.intelligence.policies import MAX_APPROVED_BUDGET, NoirPolicyEngine
from apps.projects.models import (
    ApprovedRegressionTest,
    FaultInjection,
    Project,
    RegressionExecution,
    RegressionTestDraft,
    TestRun,
)


def _sample_observation(**overrides):
    defaults = dict(
        project_id=1,
        test_id="test_noir_draft_1_r1",
        test_revision=1,
        commit_sha="a" * 40,
        environment="linux-amd64",
        attempt_number=1,
        approved_budget=5,
        execution_outcome="passed",
        expected_behavior="mode == 'fallback'",
        observed_behavior="The observed value matched.",
        execution_duration_ms=25,
        available_telemetry=TelemetrySnapshot(),
        fault_configuration=FaultConfigurationContract(),
        safety_status=SafetyStatus.SAFE,
        is_approved=True,
        cancellation_requested=False,
    )
    defaults.update(overrides)
    return ExecutionObservation(**defaults)


class ContractAndPolicyUnitTests(APITestCase):
    def test_telemetry_explicitly_marks_unavailable_measurements(self):
        snap = TelemetrySnapshot()
        payload = snap.to_dict()
        self.assertEqual(payload["collection_status"], "unavailable")
        self.assertEqual(payload["collected_fields"], [])
        self.assertIn("latency_ms", payload["unavailable_fields"])
        self.assertIsNone(payload["measurements"]["latency_ms"])

    def test_prediction_response_rejects_fabricated_scores_when_unavailable(self):
        bad = PredictionResponse(
            capability=Capability.NOIR_PREDICT,
            available=False,
            failure_probability=0.42,
        )
        with self.assertRaises(ContractValidationError):
            bad.validate()

        bad_prob = PredictionResponse(
            capability=Capability.NOIR_PREDICT,
            available=True,
            model_version="v1",
            validation_status=ValidationStatus.VALIDATED,
            failure_probability=1.5,
        )
        with self.assertRaises(ContractValidationError):
            bad_prob.validate()

    def test_policy_engine_rules_and_precedence(self):
        engine = NoirPolicyEngine()

        # Continue within fixed budget
        res = engine.evaluate(_sample_observation(attempt_number=1, approved_budget=3, execution_outcome="passed"))
        self.assertEqual(res.decision, DecisionAction.CONTINUE)
        self.assertTrue(res.allow_continue)
        self.assertEqual(res.remaining_budget, 2)

        # Exhaust budget on final pass
        res = engine.evaluate(_sample_observation(attempt_number=3, approved_budget=3, execution_outcome="passed"))
        self.assertEqual(res.decision, DecisionAction.STOP_BUDGET_EXHAUSTED)
        self.assertTrue(res.must_stop)

        # Immediate assertion failure
        res = engine.evaluate(_sample_observation(attempt_number=1, approved_budget=3, execution_outcome="failed"))
        self.assertEqual(res.decision, DecisionAction.STOP_FAILURE)

        # Runner / fixture error (error & skipped)
        for outcome in ("error", "skipped"):
            res = engine.evaluate(_sample_observation(execution_outcome=outcome))
            self.assertEqual(res.decision, DecisionAction.STOP_EXECUTION_ERROR)

        # Cancellation requested
        res = engine.evaluate(_sample_observation(cancellation_requested=True))
        self.assertEqual(res.decision, DecisionAction.STOP_CANCELLED)

        # Safety violation
        res = engine.evaluate(_sample_observation(safety_status=SafetyStatus.VIOLATED, safety_reason="cpu threshold exceeded"))
        self.assertEqual(res.decision, DecisionAction.STOP_UNSAFE)

        # Unapproved test blocked
        res = engine.evaluate(_sample_observation(is_approved=False))
        self.assertEqual(res.decision, DecisionAction.STOP_UNSAFE)
        self.assertEqual(res.policy_rule_id, "POLICY_UNAPPROVED_TEST")

        # Budget bound exceeded
        res = engine.evaluate(_sample_observation(attempt_number=4, approved_budget=3))
        self.assertEqual(res.decision, DecisionAction.STOP_UNSAFE)
        self.assertEqual(res.policy_rule_id, "POLICY_BUDGET_BOUNDS")

        res = engine.evaluate(_sample_observation(attempt_number=1, approved_budget=MAX_APPROVED_BUDGET + 1))
        self.assertEqual(res.decision, DecisionAction.STOP_UNSAFE)

    def test_model_recommendation_cannot_override_safety_or_future_gate(self):
        engine = NoirPolicyEngine()
        obs = _sample_observation(safety_status=SafetyStatus.VIOLATED)
        aggressive_pred = PredictionResponse(
            capability=Capability.NOIR_PREDICT,
            available=True,
            model_version="future-v1",
            validation_status=ValidationStatus.VALIDATED,
            recommended_action=DecisionAction.CONTINUE,
            failure_probability=0.01,
        )
        res = engine.evaluate(obs, prediction=aggressive_pred)
        self.assertEqual(res.decision, DecisionAction.STOP_UNSAFE)
        self.assertTrue(res.override_prevented)

        # Future action cannot be emitted in Phase 7 even when passing
        future_pred = PredictionResponse(
            capability=Capability.NOIR_PREDICT,
            available=True,
            model_version="future-v1",
            validation_status=ValidationStatus.VALIDATED,
            recommended_action=DecisionAction.STOP_SUFFICIENT_EVIDENCE,
            failure_probability=0.0,
        )
        pass_res = engine.evaluate(_sample_observation(attempt_number=1, approved_budget=4), prediction=future_pred)
        self.assertEqual(pass_res.decision, DecisionAction.CONTINUE)
        self.assertTrue(pass_res.override_prevented)

    def test_baseline_feature_extractor_tracks_missing_telemetry(self):
        extractor = BaselineFeatureExtractor()
        fv = extractor.extract(_sample_observation())
        self.assertEqual(fv.features["attempt_number"], 1)
        self.assertIsNone(fv.features["telemetry_latency_ms"])
        self.assertIn("telemetry_latency_ms", fv.unavailable_features)


class ControllerAndApiIntegrationTests(APITestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="owner", email="owner@example.com")
        self.other = get_user_model().objects.create_user(username="other", email="other@example.com")
        self.project = Project.objects.create(owner=self.owner, title="Intel", connection_code="NR-INTEL")
        self.fault = FaultInjection.objects.create(
            project=self.project, requested_by=self.owner, target="api", fault_type="network_delay", status="completed"
        )
        self.draft = RegressionTestDraft.objects.create(
            fault=self.fault,
            criterion_index=0,
            evidence={"criterion_expected": "Use fallback"},
            content={"setup": "s", "action": "a", "assertion": "Return fallback", "evidence_references": ["criterion_expected"], "open_questions": []},
        )
        self.pilot_url = f"/api/project/{self.project.pk}/faults/{self.fault.pk}/test-drafts/0/pilot/"
        self.review_url = self.pilot_url + "review/"
        self.status_url = f"/api/project/{self.project.pk}/intelligence/status/"
        self.decisions_url = f"/api/project/{self.project.pk}/intelligence/decisions/"
        self.client.force_authenticate(self.owner)

        preview = self.client.post(
            self.pilot_url,
            {"intent": "preview", "revision": 1, "fixture": "obs", "field": "mode", "expected": "fallback"},
            format="json",
        )
        self.digest = preview.data["digest"]
        self.client.post(
            self.pilot_url,
            {"intent": "approve", "revision": 1, "fixture": "obs", "field": "mode", "expected": "fallback", "digest": self.digest},
            format="json",
        )

    def _record(self, status="passed", attempt=1, series="s1", output="ok"):
        res = self.client.post(
            self.pilot_url,
            {
                "intent": "record",
                "revision": 1,
                "digest": self.digest,
                "commit": "a" * 40,
                "dirty": False,
                "request_id": str(uuid.uuid4()),
                "status": status,
                "output": output,
                "duration_ms": 12,
                "attempt": attempt,
                "series": series,
                "environment": "ci-linux",
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201, res.data)
        return res.data["id"]

    @patch.dict("os.environ", {"OPENAI_API_KEY": "", "GEMINI_API_KEY": "", "GROQ_API_KEY": "", "OLLAMA_HOST": ""}, clear=False)
    def test_fixed_budget_exhaustion_without_ai_credentials(self):
        run1 = self._record(status="passed", attempt=1, series="fixed")
        r1 = self.client.post(self.review_url, {"run_id": run1, "limit": 2}, format="json")
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1.data["decision"], DecisionAction.CONTINUE)
        self.assertFalse(r1.data["model_available"])
        self.assertIsNone(r1.data["model_version"])
        self.assertEqual(r1.data["prediction_contract"]["validation_status"], ValidationStatus.UNAVAILABLE)
        self.assertIsNone(r1.data["prediction_contract"]["failure_probability"])

        run2 = self._record(status="passed", attempt=2, series="fixed")
        r2 = self.client.post(self.review_url, {"run_id": run2, "limit": 2}, format="json")
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.data["decision"], DecisionAction.STOP_BUDGET_EXHAUSTED)
        self.assertEqual(r2.data["remaining_budget"], 0)
        self.assertIn("does not prove", r2.data["decision_reason"].lower())
        self.assertEqual(r2.data["run_ids"], [run1, run2])

    def test_immediate_failure_and_execution_error_and_cancellation_and_safety(self):
        fail_run = self._record(status="failed", attempt=1, series="s-fail", output="AssertionError: Noir expectation mismatch")
        r_fail = self.client.post(self.review_url, {"run_id": fail_run, "limit": 5}, format="json")
        self.assertEqual(r_fail.data["decision"], DecisionAction.STOP_FAILURE)
        self.assertEqual(r_fail.data["policy_rule_id"], "POLICY_ASSERTION_FAILURE")

        err_run = self._record(status="error", attempt=1, series="s-err", output="fixture 'obs' not found")
        r_err = self.client.post(self.review_url, {"run_id": err_run, "limit": 5}, format="json")
        self.assertEqual(r_err.data["decision"], DecisionAction.STOP_EXECUTION_ERROR)
        self.assertEqual(r_err.data["policy_rule_id"], "POLICY_EXECUTION_ERROR")

        cancel_run = self._record(status="passed", attempt=1, series="s-cancel")
        r_cancel = self.client.post(
            self.review_url, {"run_id": cancel_run, "limit": 5, "cancellation_requested": True}, format="json"
        )
        self.assertEqual(r_cancel.data["decision"], DecisionAction.STOP_CANCELLED)

        unsafe_run = self._record(status="passed", attempt=1, series="s-unsafe")
        r_unsafe = self.client.post(
            self.review_url,
            {"run_id": unsafe_run, "limit": 5, "safety_status": SafetyStatus.VIOLATED, "safety_reason": "Memory limit exceeded"},
            format="json",
        )
        self.assertEqual(r_unsafe.data["decision"], DecisionAction.STOP_UNSAFE)

    def test_unapproved_tampered_artifact_blocked_by_policy(self):
        run_id = self._record(status="passed", attempt=1, series="s-tamper")
        ApprovedRegressionTest.objects.filter(draft=self.draft, revision=1).update(source="def tampered(): pass\n")
        res = self.client.post(self.review_url, {"run_id": run_id, "limit": 5}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["decision"], DecisionAction.STOP_UNSAFE)
        self.assertEqual(res.data["policy_rule_id"], "POLICY_UNAPPROVED_TEST")

    def test_invalid_intelligence_provider_response_falls_back_safely(self):
        class BrokenProvider(IntelligenceProvider):
            capability = Capability.NOIR_PREDICT
            provider_name = "broken-test-provider"

            def model_status(self, project_id=None):
                return DeterministicUnavailableProvider().model_status(project_id)

            def predict(self, request: PredictionRequest):
                return {"capability": Capability.NOIR_PREDICT, "available": False, "validation_status": "unavailable", "failure_probability": 0.99}

        registry = IntelligenceProviderRegistry()
        registry.register(BrokenProvider(), project_id=self.project.pk)

        run_id = self._record(status="passed", attempt=1, series="s-broken")
        reg_exec = RegressionExecution.objects.select_related("run", "approval__draft__fault").get(run_id=run_id)
        controller = DeterministicExecutionController(provider_registry=registry)
        decision = controller.evaluate_regression_execution(self.project, reg_exec, max_attempts=3)
        self.assertEqual(decision.decision, DecisionAction.CONTINUE)
        self.assertFalse(decision.model_available)
        self.assertTrue(decision.prediction_contract.get("invalid_response_intercepted"))

    def test_intelligence_status_and_authorization_isolation(self):
        run_id = self._record(status="passed", attempt=1, series="s-auth")
        self.client.post(self.review_url, {"run_id": run_id, "limit": 3}, format="json")

        status_res = self.client.get(self.status_url)
        self.assertEqual(status_res.status_code, 200)
        self.assertEqual(status_res.data["engine_mode"], "deterministic_local_policy")
        self.assertFalse(status_res.data["ml_model_available"])
        self.assertFalse(status_res.data["external_ai_required"])
        self.assertEqual(status_res.data["recorded_decisions_count"], 1)

        decisions_res = self.client.get(self.decisions_url)
        self.assertEqual(decisions_res.status_code, 200)
        self.assertEqual(len(decisions_res.data), 1)
        self.assertEqual(decisions_res.data[0]["decision"], DecisionAction.CONTINUE)

        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(self.status_url).status_code, 403)
        self.assertEqual(self.client.get(self.decisions_url).status_code, 403)
        self.assertEqual(self.client.post(self.review_url, {"run_id": run_id, "limit": 3}, format="json").status_code, 403)

    @patch("requests.post", side_effect=AssertionError("External AI HTTP request attempted"))
    @patch("requests.request", side_effect=AssertionError("External AI HTTP request attempted"))
    def test_core_workflows_succeed_with_external_ai_network_disabled(self, _req, _post):
        run_id = self._record(status="passed", attempt=1, series="offline-check")
        res = self.client.post(self.review_url, {"run_id": run_id, "limit": 2}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["decision"], DecisionAction.CONTINUE)
        rec = self.client.post(f"/api/project/{self.project.pk}/experiment-recommendations/", format="json")
        self.assertEqual(rec.status_code, 200)

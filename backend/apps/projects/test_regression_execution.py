import uuid
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.intelligence.models import ExecutionDecision
from apps.projects.models import FaultInjection, Project, RegressionExecution, RegressionTestDraft, TestRun


class RegressionPilotTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="reviewer", email="reviewer@example.com")
        self.project = Project.objects.create(owner=self.user, title="Pilot", connection_code="NR-PILOT")
        fault = FaultInjection.objects.create(project=self.project, requested_by=self.user, target="pilot", fault_type="network_delay")
        self.draft = RegressionTestDraft.objects.create(fault=fault, criterion_index=0, evidence={}, content={})
        self.url = f"/api/project/{self.project.pk}/faults/{fault.pk}/test-drafts/0/pilot/"
        self.client.force_authenticate(self.user)
        self.mapping = {"intent": "preview", "revision": 1, "fixture": "noir_observation", "field": "mode", "expected": "fallback"}

    def post(self, **updates):
        return self.client.post(self.url, {**self.mapping, **updates}, format="json")

    def test_approval_and_run_history(self):
        preview = self.post()
        self.assertEqual(preview.status_code, 200)
        pilot_get = self.client.get(self.url)
        self.assertIsNone(pilot_get.data["approval"])
        self.assertEqual(pilot_get.data["engine_status"]["engine_mode"], "deterministic_local_policy")
        self.assertFalse(pilot_get.data["engine_status"]["ml_model_available"])
        self.assertEqual(self.post(intent="approve", digest="stale").status_code, 409)
        digest = preview.data["digest"]
        self.assertEqual(self.post(intent="approve", digest=digest).data, preview.data)
        self.draft.revision = 2
        self.draft.save()
        self.assertEqual(self.post().status_code, 409)
        self.assertIsNone(self.client.get(self.url).data["approval"])
        self.assertEqual(self.client.get(self.url + "?revision=1").data["approval"], preview.data)
        for status in ("failed", "passed", "error"):
            result = dict(intent="record", status=status, digest=digest, output="sample", duration_ms=15,
                          commit="a"*40, dirty=False, request_id=str(uuid.uuid4()))
            self.assertEqual(self.post(**result).status_code, 201)
            self.assertEqual(self.post(**result).status_code, 200)
        self.assertEqual(len(self.client.get(self.url).data["history"]), 3)
        self.assertEqual(TestRun.objects.get(status="error").failed_tests, 0)

    def test_deterministic_loop_decisions_and_saved_evidence(self):
        digest = self.post().data["digest"]
        self.post(intent="approve", digest=digest)
        ids = []
        for attempt, status, decision in [(1, "passed", "CONTINUE"), (2, "failed", "STOP_FAILURE")]:
            run = self.post(intent="record", status=status, digest=digest, output="sample", duration_ms=20,
                            commit="a"*40, dirty=False, request_id=str(uuid.uuid4()), attempt=attempt, series="loop")
            ids.append(run.data["id"])
            result = self.client.post(self.url + "review/", {"run_id": ids[-1], "limit": 5}, format="json")
            self.assertEqual(result.status_code, 200, result.data)
            self.assertEqual(result.data["decision"], decision)
            self.assertEqual(result.data["run_ids"], ids)
            self.assertFalse(result.data["model_available"])
            self.assertIsNone(result.data["model_version"])
            self.assertEqual(result.data["engine_mode"], "deterministic_local_policy")
            # Idempotent re-evaluation returns identical persisted decision
            repeat_call = self.client.post(self.url + "review/", {"run_id": ids[-1], "limit": 5}, format="json")
            self.assertEqual(repeat_call.status_code, 200)
            self.assertEqual(repeat_call.data["id"], result.data["id"])
        self.assertEqual(ExecutionDecision.objects.filter(project=self.project).count(), 2)
        history = self.client.get(self.url).data["history"]
        self.assertEqual(history[0]["decision_record"]["decision"], "STOP_FAILURE")
        self.assertEqual(history[0]["insight"]["decision"], "STOP_FAILURE")

    def test_preserves_legacy_historical_ai_review(self):
        digest = self.post().data["digest"]
        self.post(intent="approve", digest=digest)
        run_resp = self.post(intent="record", status="passed", digest=digest, output="ok", duration_ms=10,
                             commit="a"*40, dirty=False, request_id=str(uuid.uuid4()), attempt=1, series="legacy")
        legacy_insight = {
            "decision": "repeat",
            "observation": "Historical AI review preserved",
            "possible_cause": "Unknown",
            "uncertainty": "Limited sample",
            "next_check": "Re-run test",
            "run_ids": [run_resp.data["id"]],
        }
        RegressionExecution.objects.filter(run_id=run_resp.data["id"]).update(insight=legacy_insight)
        res = self.client.post(self.url + "review/", {"run_id": run_resp.data["id"], "limit": 5}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["decision"], "repeat")
        self.assertTrue(res.data["legacy_review"])
        self.assertIsNone(self.client.get(self.url).data["history"][0]["decision_record"])
        self.assertEqual(self.client.get(self.url).data["history"][0]["insight"], legacy_insight)

    def test_access(self):
        other = get_user_model().objects.create_user(username="other", email="other@example.com")
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.post().status_code, 403)
        self.assertEqual(self.client.post(self.url + "review/", {"run_id": 1, "limit": 5}, format="json").status_code, 403)

import uuid
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.projects.models import FaultInjection, Project, RegressionTestDraft, TestRun


class RegressionPilotTests(APITestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(username="reviewer", email="reviewer@example.com")
        project = Project.objects.create(owner=user, title="Pilot", connection_code="NR-PILOT")
        fault = FaultInjection.objects.create(project=project, requested_by=user, target="pilot", fault_type="network_delay")
        self.draft = RegressionTestDraft.objects.create(fault=fault, criterion_index=0, evidence={}, content={})
        self.url = f"/api/project/{project.pk}/faults/{fault.pk}/test-drafts/0/pilot/"
        self.client.force_authenticate(user)
        self.mapping = {"intent": "preview", "revision": 1, "fixture": "noir_observation", "field": "mode", "expected": "fallback"}

    def post(self, **updates):
        return self.client.post(self.url, {**self.mapping, **updates}, format="json")

    def test_approval_and_run_history(self):
        preview = self.post()
        self.assertEqual(preview.status_code, 200)
        self.assertIsNone(self.client.get(self.url).data["approval"])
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

    def test_access(self):
        other = get_user_model().objects.create_user(username="other", email="other@example.com")
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.post().status_code, 403)

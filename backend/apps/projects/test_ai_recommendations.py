from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.projects.models import FaultInjection, Project


class RecommendationTests(APITestCase):
    def setUp(self):
        owner = get_user_model().objects.create_user(username="tester", email="tester@example.org")
        self.client.force_authenticate(owner)
        self.project = Project.objects.create(owner=owner, title="Demo", connection_code="DEMO")
        self.url = f"/api/project/{self.project.pk}/"

    @patch.dict("os.environ", {"OPENAI_API_KEY": ""}, clear=False)
    def test_retry_only_selection_and_unmapped_change_without_ai(self):
        run = {"commit": "b" * 40, "environment": "ci", "series": "job", "attempt": 2,
               "xml": '<testsuite><testcase classname="api" name="fallback"/></testsuite>'}
        upload = self.client.post(self.url + "case-history/junit/", run, format="json")
        self.assertEqual(upload.status_code, 201, upload.data)
        detail = self.client.get(self.url + f"case-history/runs/{upload.data['run_id']}/")
        test_id = detail.data["cases"][0]["test_id"]
        data = {"base_commit": "a" * 40, "head_commit": run["commit"], "environment": "ci",
                "changed_files": ["api/main.py", "config.yml"], "test_map": {"api/*": [test_id]}}
        url = self.url + "test-selection/"
        response = self.client.post(url, data, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(response.data["full_suite_required"])
        self.assertEqual(response.data["evaluation"]["predicted_tests_observed"], 1)
        self.assertIn("noir.test-map.json", response.data["explanation"])
        self.assertEqual(self.client.post(url, data, format="json").status_code, 200)
        self.assertEqual(self.client.get(url).data[0]["id"], response.data["id"])

    @patch.dict("os.environ", {"OPENAI_API_KEY": ""}, clear=False)
    def test_deterministic_proposal_uses_project_history_without_queueing(self):
        fault = FaultInjection.objects.create(project=self.project, fault_type="network_delay",
                                               requested_by=self.project.owner, target="api", status="completed")
        url = self.url + "experiment-recommendations/"
        result = self.client.post(url)
        self.assertEqual(result.status_code, 200, result.data)
        self.assertEqual(result.data["engine_mode"], "deterministic_local_policy")
        self.assertFalse(result.data["ml_model_available"])
        self.assertTrue(1 <= len(result.data["proposals"]) <= 3)
        # Never queues new FaultInjection rows
        self.assertEqual(FaultInjection.objects.count(), 1)
        # Untested fault types are prioritized first
        self.assertNotEqual(result.data["proposals"][0]["fault_type"], "network_delay")

from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.projects.models import FaultInjection, Project


class RegressionDraftTests(APITestCase):
    def setUp(self):
        owner = get_user_model().objects.create_user(username="author", email="author@example.com")
        project = Project.objects.create(owner=owner, title="Draft tests", connection_code="NR-DRAFT")
        self.fault = FaultInjection.objects.create(project=project, requested_by=owner,
            fault_type="network_delay", target="service", status="completed",
            parameters={"delay_ms": 500, "api_key": "never-send"})
        self.url = f"/api/project/{project.pk}/faults/{self.fault.pk}/test-drafts/"
        self.client.force_authenticate(owner)
        self.criteria = [{"criterion": "Fallback", "expected": "", "actual": "Timeout at https://internal/?key=private", "passed": False}]
        report = patch("apps.projects.regression_drafts.generate_experiment_report", return_value={"hypothesis": {
            "criteria_evaluated": self.criteria, "expected_behavior": "", "observed_behavior": "timeout"}})
        report.start()
        self.addCleanup(report.stop)

    @patch("apps.projects.regression_drafts.requests.post")
    @patch.dict("os.environ", {"OPENAI_API_KEY": "test"})
    def test_review_lifecycle(self, provider):
        import json
        form = {"criterion_index": 0, "criterion": "Fallback"}
        self.assertEqual(self.client.post(self.url, form, format="json").data["code"], "expected_behavior_required")
        provider.assert_not_called()
        content = {"setup": "Enable fallback", "action": "Simulate delay", "assertion": "Fallback is served",
                   "evidence_references": ["developer_expected"], "open_questions": []}
        provider.return_value.json.return_value = {"choices": [{"message": {"content": json.dumps(content)}}]}
        form["expected_behavior"] = "Use fallback"
        created = self.client.post(self.url, form, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        payload = str(provider.call_args.kwargs["json"])
        for secret in ("never-send", "internal", "key=private"):
            self.assertNotIn(secret, payload)
        self.assertIn("parameters.delay_ms", payload)
        self.assertEqual(self.client.post(self.url, form, format="json").status_code, 200)
        provider.assert_called_once()
        edit = {"criterion_index": 0, "revision": 1, "content": dict(content, assertion="Cached response is served")}
        self.assertEqual(self.client.patch(self.url, edit, format="json").status_code, 200)
        self.assertEqual(self.client.patch(self.url, edit, format="json").status_code, 409)
        self.assertEqual(self.client.get(self.url).data[0]["content"], edit["content"])

    def test_edit_without_source_expectation(self):
        self.fault.test_drafts.create(criterion_index=0, evidence={}, content={})
        response = self.client.patch(self.url, {"criterion_index": 0, "revision": 1}, format="json")
        self.assertEqual(response.status_code, 409)

    def test_passed_and_unauthorized(self):
        self.criteria[0]["passed"] = True
        form = {"criterion_index": 0, "criterion": "Fallback"}
        self.assertEqual(self.client.post(self.url, form, format="json").status_code, 400)
        self.client.force_authenticate(get_user_model().objects.create_user(username="other", email="other@example.com"))
        for method in ("get", "post", "patch"):
            self.assertEqual(getattr(self.client, method)(self.url).status_code, 403)

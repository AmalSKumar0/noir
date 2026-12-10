from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.projects.models import FaultInjection, Project


class RegressionDraftTests(APITestCase):
    def setUp(self):
        owner = get_user_model().objects.create_user(username="author", email="author@example.com")
        project = Project.objects.create(owner=owner, title="Draft tests", connection_code="NR-DRAFT")
        self.fault = FaultInjection.objects.create(
            project=project,
            requested_by=owner,
            fault_type="network_delay",
            target="service",
            status="completed",
            parameters={"delay_ms": 500, "api_key": "never-send"},
        )
        self.url = f"/api/project/{project.pk}/faults/{self.fault.pk}/test-drafts/"
        self.client.force_authenticate(owner)
        self.criteria = [{"criterion": "Fallback", "expected": "", "actual": "Timeout at https://internal/?key=private", "passed": False}]
        report = patch("apps.projects.regression_drafts.generate_experiment_report", return_value={"hypothesis": {
            "criteria_evaluated": self.criteria, "expected_behavior": "", "observed_behavior": "timeout"}})
        report.start()
        self.addCleanup(report.stop)

    @patch.dict("os.environ", {"OPENAI_API_KEY": ""}, clear=False)
    def test_deterministic_template_review_lifecycle_without_ai_key(self):
        form = {"criterion_index": 0, "criterion": "Fallback"}
        self.assertEqual(self.client.post(self.url, form, format="json").data["code"], "expected_behavior_required")

        form["expected_behavior"] = "Use fallback"
        created = self.client.post(self.url, form, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        payload = str(created.data)
        for secret in ("never-send", "internal", "key=private"):
            self.assertNotIn(secret, payload)
        self.assertIn("parameters.delay_ms", payload)
        self.assertIn("developer_expected", created.data["content"]["evidence_references"])
        self.assertEqual(self.client.post(self.url, form, format="json").status_code, 200)

        edit = {
            "criterion_index": 0,
            "revision": 1,
            "content": dict(created.data["content"], assertion="Cached response is served"),
        }
        self.assertEqual(self.client.patch(self.url, edit, format="json").status_code, 200)
        self.assertEqual(self.client.patch(self.url, edit, format="json").status_code, 409)
        self.assertEqual(self.client.get(self.url).data[0]["content"], edit["content"])

    def test_unsupported_fault_template_requests_input(self):
        self.fault.fault_type = "custom_unknown_fault"
        self.fault.save(update_fields=["fault_type"])
        response = self.client.post(
            self.url,
            {"criterion_index": 0, "criterion": "Fallback", "expected_behavior": "Use fallback"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["code"], "unsupported_fault_template")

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

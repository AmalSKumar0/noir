from unittest.mock import patch
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.projects.models import Project


class RequirementTests(APITestCase):
    def setUp(self):
        owner = get_user_model().objects.create_user(username="writer", email="writer@example.org")
        project = Project.objects.create(owner=owner, title="Requirements", connection_code="NR-REQ")
        self.client.force_authenticate(owner)
        self.url = f"/api/project/{project.pk}/requirements/"

    @patch("apps.projects.requirements.request_json")
    @patch("apps.projects.regression_drafts.request_json")
    def test_requirement_to_approved_test(self, generate, analyze):
        text = "Retry failed jobs. Show the final outcome."
        analyze.return_value = {"behaviors": [
            {"title": "Retry", "excerpt": "Retry failed jobs.", "questions": ["Which errors?", "How many retries?"]},
            {"title": "Display result", "excerpt": "Show the final outcome.", "questions": []}]}
        result = self.client.post(self.url, {"text": text}, format="json")
        self.assertEqual(result.status_code, 201, result.data)
        url = f"{self.url}{result.data['id']}/"
        drafts = url + "test-drafts/"
        form = {"criterion_index": 0}
        self.assertEqual(self.client.post(drafts, form, format="json").status_code, 400)
        invalid = self.client.patch(url, dict(form, revision="x", answers=["", ""]), format="json")
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(self.client.patch(url, dict(form, revision="1", answers=["Timeouts", ""]), format="json").status_code, 200)
        self.assertEqual(self.client.get(url).data["behaviors"][0]["answers"], ["Timeouts", ""])
        answers = dict(form, revision=2, answers=["Timeouts", "Two"])
        self.assertEqual(self.client.patch(url, answers, format="json").status_code, 200)
        self.assertEqual(self.client.patch(url, answers, format="json").status_code, 409)
        generate.return_value = {"setup": "Queue job", "action": "Simulate timeout", "assertion": "Observe two retries",
            "evidence_references": ["requirement_excerpt", "decision_1", "decision_2"], "open_questions": []}
        response = self.client.post(drafts, form, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertIn("Two", response.data["evidence"]["decision_2"])
        content = dict(response.data["content"], setup="Queue one job")
        self.assertEqual(self.client.patch(drafts, dict(form, revision=1, content=content), format="json").status_code, 200)
        self.assertEqual(self.client.get(url).data["drafts"][0]["content"], content)
        mapping = dict(revision=2, fixture="job_result", field="retry_count", expected=2)
        pilot = drafts + "0/pilot/"
        preview = self.client.post(pilot, dict(mapping, intent="preview"), format="json")
        self.assertEqual(preview.status_code, 200, preview.data)
        self.assertEqual(self.client.post(pilot, dict(mapping, intent="approve", digest=preview.data["digest"]), format="json").status_code, 200)
        self.assertIn("expected = 2", self.client.get(pilot).data["approval"]["source"])
        self.client.force_authenticate(get_user_model().objects.create_user(username="other", email="other@example.org"))
        for target in (self.url, url, drafts, pilot):
            self.assertEqual(self.client.get(target).status_code, 403)

    @patch("apps.projects.requirements.request_json")
    def test_reject_invented_quote(self, analyze):
        analyze.return_value = {"behaviors": [{"title": "Retry", "excerpt": "Retry three times", "questions": []}]}
        self.assertEqual(self.client.post(self.url, {"text": "Retry"}, format="json").status_code, 503)
        self.assertEqual(self.client.get(self.url).data, [])

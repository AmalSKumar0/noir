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

    @patch.dict("os.environ", {"OPENAI_API_KEY": ""}, clear=False)
    def test_requirement_to_approved_test_without_external_ai(self):
        text = "Retry failed jobs. Show the final outcome."
        result = self.client.post(self.url, {"text": text}, format="json")
        self.assertEqual(result.status_code, 201, result.data)
        self.assertEqual(len(result.data["behaviors"]), 2)
        self.assertEqual(result.data["behaviors"][0]["excerpt"], "Retry failed jobs.")
        self.assertTrue(len(result.data["behaviors"][0]["questions"]) >= 1)

        url = f"{self.url}{result.data['id']}/"
        drafts = url + "test-drafts/"
        form = {"criterion_index": 0}
        self.assertEqual(self.client.post(drafts, form, format="json").status_code, 400)
        invalid = self.client.patch(url, dict(form, revision="x", answers=["", ""]), format="json")
        self.assertEqual(invalid.status_code, 400)

        n_questions = len(result.data["behaviors"][0]["questions"])
        partial_answers = ["Timeouts"] + [""] * (n_questions - 1)
        self.assertEqual(self.client.patch(url, dict(form, revision="1", answers=partial_answers), format="json").status_code, 200)
        self.assertEqual(self.client.get(url).data["behaviors"][0]["answers"], partial_answers)

        full_answers = ["Timeouts", "Two"][:n_questions]
        answers = dict(form, revision=2, answers=full_answers)
        self.assertEqual(self.client.patch(url, answers, format="json").status_code, 200)
        self.assertEqual(self.client.patch(url, answers, format="json").status_code, 409)

        response = self.client.post(drafts, form, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertIn("requirement_excerpt", response.data["content"]["evidence_references"])
        self.assertIn("decision_1", response.data["content"]["evidence_references"])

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

    def test_unmatched_requirement_requests_structured_input_and_rejects_bad_excerpt(self):
        unmatched = self.client.post(self.url, {"text": "Keep billing ledger consistent."}, format="json")
        self.assertEqual(unmatched.status_code, 400)
        self.assertEqual(unmatched.data["code"], "structured_input_required")

        # Reject invented excerpt not present in requirement text
        bad_structured = self.client.post(
            self.url,
            {
                "text": "Keep billing ledger consistent.",
                "behaviors": [{"title": "Ledger", "excerpt": "Invented text", "questions": []}],
            },
            format="json",
        )
        self.assertEqual(bad_structured.status_code, 400)
        self.assertEqual(self.client.get(self.url).data, [])

        # Accept valid developer-supplied structured behavior
        valid_structured = self.client.post(
            self.url,
            {
                "text": "Keep billing ledger consistent.",
                "behaviors": [{"title": "Ledger consistency", "excerpt": "Keep billing ledger consistent.", "questions": []}],
            },
            format="json",
        )
        self.assertEqual(valid_structured.status_code, 201, valid_structured.data)

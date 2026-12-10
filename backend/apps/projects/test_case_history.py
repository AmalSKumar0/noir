from unittest.mock import patch
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from apps.projects.models import Project, TestRun, TestCaseResult


class CaseHistoryTests(APITestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(username="owner", email="owner@example.org")
        project = Project.objects.create(owner=user, title="Pilot", connection_code="P4-PILOT")
        self.client.force_authenticate(user)
        self.url = f"/api/project/{project.pk}/case-history/"
        self.meta = {"commit": "a"*40, "environment": "ci-linux", "series": "job-1", "attempt": 1}

    def upload(self, child="", **overrides):
        xml = f'<testsuite name="suite"><testcase classname="jobs" name="retry" time="0.2">{child}</testcase></testsuite>'
        return self.client.post(self.url+"junit/", {**self.meta, "xml": xml, **overrides}, format="json")

    def candidates(self):
        return self.client.get(self.url+"candidates/").data["candidates"]

    @patch.dict("os.environ", {"OPENAI_API_KEY": ""}, clear=False)
    def test_conflicting_runs_and_deterministic_summary(self):
        failure = '<failure message="timeout at https://private/path"/>'
        failed = self.upload(failure)
        self.assertEqual(failed.status_code, 201, failed.data)
        self.assertEqual(self.upload(failure).status_code, 200)
        self.assertEqual(self.upload().status_code, 409)
        self.upload(commit="b"*40)
        self.upload(environment="ci-windows")
        self.upload("<error/>", series="env-error")
        self.upload("<skipped/>", series="skipped")
        self.assertEqual(self.candidates(), [])
        retry = self.upload(attempt=2)
        self.upload(series="job-2")
        self.upload(failure, series="job-3")
        row, = self.candidates()
        self.assertEqual((row["passes"], row["failures"], row["first_passes"], row["series_count"]), (2, 2, 1, 3))
        detail = self.client.get(self.url+f"runs/{retry.data['run_id']}/").data
        self.assertEqual((detail["attempt"], detail["cases"][0]["duration_ms"]), (2, 200))
        groups = self.client.get(self.url+"failure-groups/", row)
        self.assertEqual(groups.status_code, 200)
        group, = groups.data["groups"]
        self.assertEqual((group["samples"], group["run"]), (2, row["fail_run"]))
        self.assertNotIn("private/path", group["message"])

        summary = self.client.post(self.url+"candidates/", row, format="json")
        self.assertEqual(summary.status_code, 200)
        self.assertIn(row["fail_run"], summary.data["runs"])
        self.assertEqual(summary.data["engine_mode"], "deterministic_local_policy")
        self.assertNotIn("private/path", summary.data["summary"])

    def test_invalid_or_unauthorized_import(self):
        for xml in ("garbage", "<testsuite/>", '<testsuite><testcase name="x"/><testcase name="x"/></testsuite>'):
            self.assertEqual(self.upload(xml=xml).status_code, 400)
        self.assertEqual(TestRun.objects.count(), 0)
        self.assertEqual(TestCaseResult.objects.count(), 0)
        user = get_user_model().objects.create_user(username="other", email="other@example.org")
        self.client.force_authenticate(user)
        self.assertEqual(self.upload().status_code, 403)
        self.assertEqual(self.client.get(self.url+"candidates/").status_code, 403)

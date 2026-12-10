import hashlib
import uuid
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.campaigns.budget import BudgetExhaustedError, ExecutionBudgetManager
from apps.campaigns.coordinator import CampaignOrchestrator
from apps.campaigns.lifecycle import InvalidStateTransition, transition_campaign
from apps.campaigns.models import (
    ActiveFaultLease,
    CampaignRunner,
    CampaignTestItem,
    ExecutionAttempt,
    TestingCampaign,
)
from apps.projects.models import (
    ApprovedRegressionTest,
    FaultInjection,
    Framework,
    Project,
    ProjectProfile,
    RegressionTestDraft,
    TestRequirement,
)


class CampaignInfrastructureTests(APITestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="lead", email="lead@example.com")
        self.other = get_user_model().objects.create_user(username="outsider", email="outsider@example.com")
        self.project = Project.objects.create(owner=self.owner, title="Campaigns", connection_code="NR-CAMP")
        framework = Framework.objects.create(name="Pytest", language="Python", default_test_command="pytest", detection_file="pytest.ini")
        ProjectProfile.objects.create(
            project=self.project,
            framework=framework,
            operating_system="Linux",
            docker_containers=[{"name": "api", "status": "running"}, {"name": "worker", "status": "running"}],
        )

        self.fault = FaultInjection.objects.create(
            project=self.project, requested_by=self.owner, target="api", fault_type="network_delay", status="completed"
        )
        self.req = TestRequirement.objects.create(project=self.project, text="Retry failed jobs.", behaviors=[])
        self.draft1 = RegressionTestDraft.objects.create(
            fault=self.fault, criterion_index=0, evidence={"criterion_expected": "fallback"}, content={"assertion": "Return fallback"}
        )
        self.draft2 = RegressionTestDraft.objects.create(
            requirement=self.req, criterion_index=0, evidence={"requirement_excerpt": "Retry"}, content={"assertion": "Retry twice"}
        )
        src1 = "def test_noir_draft_1_r1(request):\n    assert True\n"
        src2 = "def test_noir_draft_2_r1(request):\n    assert True\n"
        self.app1 = ApprovedRegressionTest.objects.create(
            draft=self.draft1, revision=1, source=src1, digest=hashlib.sha256(src1.encode()).hexdigest(), snapshot={"content": {"assertion": "Return fallback"}}
        )
        self.app2 = ApprovedRegressionTest.objects.create(
            draft=self.draft2, revision=1, source=src2, digest=hashlib.sha256(src2.encode()).hexdigest(), snapshot={"content": {"assertion": "Retry twice"}}
        )
        self.base_url = f"/api/project/{self.project.pk}/campaigns/"
        self.client.force_authenticate(self.owner)

    def _create_campaign(self, **overrides):
        payload = {
            "name": "Resilience Suite",
            "objective": "Verify fallback and retry invariants",
            "environment": "development",
            "commit_sha": "a" * 40,
            "strategy": "sequential",
            "max_total_attempts": 4,
            "max_attempts_per_test": 2,
            "max_concurrency": 1,
            "max_duration_seconds": 300,
            "stop_on_failure": True,
            "items": [
                {"approval_id": self.app1.pk, "mandatory": True, "max_attempts": 2, "target_component": "api"},
                {"approval_id": self.app2.pk, "mandatory": True, "max_attempts": 2, "target_component": "worker"},
            ],
        }
        payload.update(overrides)
        return self.client.post(self.base_url, payload, format="json")

    def _ack_and_submit(self, campaign_id, disp, status="passed", cleanup=None):
        uid = disp["attempt_uid"]
        token = disp["lease_token"]
        ack = self.client.post(
            f"{self.base_url}{campaign_id}/attempts/{uid}/ack/",
            {"lease_token": token, "runner_uid": "runner-1"},
            format="json",
        )
        self.assertEqual(ack.status_code, 200, ack.data)
        body = {
            "lease_token": token,
            "digest": disp["digest"],
            "commit": "a" * 40,
            "dirty": False,
            "request_id": str(uuid.uuid4()),
            "status": status,
            "output": f"outcome {status}",
            "duration_ms": 25,
        }
        if cleanup is not None:
            body["cleanup"] = cleanup
        return self.client.post(f"{self.base_url}{campaign_id}/attempts/{uid}/result/", body, format="json")

    @patch("requests.post", side_effect=AssertionError("External AI HTTP call forbidden"))
    def test_sequential_fixed_budget_execution_and_report_without_ai(self, _post):
        created = self._create_campaign(strategy="sequential", max_total_attempts=4, max_attempts_per_test=2)
        self.assertEqual(created.status_code, 201, created.data)
        cid = created.data["id"]

        approved_list = self.client.get(self.base_url + "approved-tests/")
        self.assertEqual(approved_list.status_code, 200)
        self.assertEqual(len(approved_list.data), 2)

        self.assertEqual(self.client.post(f"{self.base_url}{cid}/validate/").status_code, 200)
        start = self.client.post(f"{self.base_url}{cid}/start/")
        self.assertEqual(start.status_code, 200)
        self.assertEqual(start.data["status"], "RUNNING")
        self.assertTrue(bool(start.data["pinned_snapshot"]["items"]))

        executed_order = []
        for _ in range(4):
            disp = self.client.post(f"{self.base_url}{cid}/dispatch/", {"runner_uid": "runner-1"}, format="json").data
            self.assertEqual(disp["action"], "execute")
            executed_order.append(disp["test_id"])
            res = self._ack_and_submit(cid, disp, status="passed")
            self.assertEqual(res.status_code, 201, res.data)
            # Duplicate result submission is idempotent
            dup = self.client.post(
                f"{self.base_url}{cid}/attempts/{disp['attempt_uid']}/result/",
                {
                    "lease_token": disp["lease_token"],
                    "digest": disp["digest"],
                    "commit": "a" * 40,
                    "dirty": False,
                    "request_id": str(uuid.uuid4()),
                    "status": "passed",
                    "output": "dup",
                    "duration_ms": 1,
                },
                format="json",
            )
            self.assertEqual(dup.status_code, 200)
            self.assertTrue(dup.data["idempotent"])

        # Sequential order executes item1 twice then item2 twice
        self.assertEqual(executed_order[:2], [f"test_noir_draft_{self.draft1.pk}_r1"] * 2)
        self.assertEqual(executed_order[2:], [f"test_noir_draft_{self.draft2.pk}_r1"] * 2)

        detail = self.client.get(f"{self.base_url}{cid}/").data
        self.assertEqual(detail["status"], "COMPLETED")
        self.assertEqual(detail["attempts_completed"], 4)

        report = self.client.get(f"{self.base_url}{cid}/report/").data
        self.assertEqual(report["summary"]["tests_selected"], 2)
        self.assertEqual(report["summary"]["tests_executed"], 2)
        self.assertEqual(report["summary"]["tests_not_executed_count"], 0)
        self.assertFalse(report["ml_model_available"])

    def test_stop_on_failure_and_distinguish_not_executed_tests(self):
        cid = self._create_campaign(strategy="stop_on_failure", stop_on_failure=True).data["id"]
        self.client.post(f"{self.base_url}{cid}/start/")
        disp = self.client.post(f"{self.base_url}{cid}/dispatch/", {"runner_uid": "r1"}, format="json").data
        res = self._ack_and_submit(cid, disp, status="failed")
        self.assertEqual(res.data["decision"], "STOP_FAILURE")
        self.assertEqual(res.data["campaign_status"], "FAILED")

        report = self.client.get(f"{self.base_url}{cid}/report/").data
        self.assertEqual(report["summary"]["tests_executed"], 1)
        self.assertEqual(report["summary"]["tests_not_executed_count"], 1)
        self.assertEqual(report["summary"]["assertion_failures"], 1)

    def test_runner_error_and_full_suite_unrelated_tests_continue_when_stop_on_failure_false(self):
        cid = self._create_campaign(strategy="full_suite", stop_on_failure=False, max_total_attempts=2, max_attempts_per_test=1).data["id"]
        self.client.post(f"{self.base_url}{cid}/start/")
        d1 = self.client.post(f"{self.base_url}{cid}/dispatch/", {"runner_uid": "r1"}, format="json").data
        self._ack_and_submit(cid, d1, status="error")
        d2 = self.client.post(f"{self.base_url}{cid}/dispatch/", {"runner_uid": "r1"}, format="json").data
        self.assertEqual(d2["action"], "execute")
        self._ack_and_submit(cid, d2, status="passed")

        report = self.client.get(f"{self.base_url}{cid}/report/").data
        self.assertEqual(report["status"], "FAILED")
        self.assertEqual(report["summary"]["infrastructure_failures"], 1)
        self.assertEqual(report["summary"]["tests_passed"], 1)

    def test_controlled_parallel_prevents_conflicting_fault_targets(self):
        cid = self._create_campaign(
            strategy="controlled_parallel",
            max_concurrency=2,
            approved_fault_config={"fault_type": "network_delay", "target": "api", "parameters": {"duration": 10, "latency_ms": 200}},
            items=[
                {"approval_id": self.app1.pk, "mandatory": True, "max_attempts": 1, "target_component": "api", "fault_config": {"fault_type": "network_delay", "target": "api", "parameters": {"duration": 10, "latency_ms": 200}}},
                {"approval_id": self.app2.pk, "mandatory": True, "max_attempts": 1, "target_component": "api", "fault_config": {"fault_type": "cpu_stress", "target": "api", "parameters": {"duration": 10, "workers": 1}}},
            ],
        ).data["id"]
        self.client.post(f"{self.base_url}{cid}/start/")
        d1 = self.client.post(f"{self.base_url}{cid}/dispatch/", {"runner_uid": "r1"}, format="json").data
        self.assertEqual(d1["action"], "execute")
        # Second worker asking concurrently while 'api' has an active fault lease must wait
        d2 = self.client.post(f"{self.base_url}{cid}/dispatch/", {"runner_uid": "r2"}, format="json").data
        self.assertEqual(d2["action"], "wait")
        self._ack_and_submit(cid, d1, status="passed", cleanup={"verified": True})
        d2_after = self.client.post(f"{self.base_url}{cid}/dispatch/", {"runner_uid": "r2"}, format="json").data
        self.assertEqual(d2_after["action"], "execute")

    def test_pause_resume_and_revalidation_and_cancellation_without_intelligence(self):
        cid = self._create_campaign(
            approved_fault_config={"fault_type": "network_delay", "target": "api", "parameters": {"duration": 15, "latency_ms": 200}},
        ).data["id"]
        self.client.post(f"{self.base_url}{cid}/start/")
        disp = self.client.post(f"{self.base_url}{cid}/dispatch/", {"runner_uid": "r1"}, format="json").data
        self.assertEqual(disp["action"], "execute")
        fault_lease_id = disp["fault_lease_id"]

        # Pause requests cleanup of active fault first
        pause = self.client.post(f"{self.base_url}{cid}/pause/")
        self.assertEqual(pause.data["status"], "PAUSING")
        self._ack_and_submit(cid, disp, status="passed", cleanup={"verified": True})
        self.assertEqual(self.client.get(f"{self.base_url}{cid}/").data["status"], "PAUSED")

        resumed = self.client.post(f"{self.base_url}{cid}/resume/")
        self.assertEqual(resumed.status_code, 200)
        self.assertEqual(resumed.data["status"], "RUNNING")

        # Cancel works even if intelligence controller raises
        disp2 = self.client.post(f"{self.base_url}{cid}/dispatch/", {"runner_uid": "r1"}, format="json").data
        with patch("apps.intelligence.controller.DeterministicExecutionController.evaluate_regression_execution", side_effect=RuntimeError("intel down")):
            cancel = self.client.post(f"{self.base_url}{cid}/cancel/")
            self.assertEqual(cancel.data["status"], "CANCELLING")
            self._ack_and_submit(cid, disp2, status="cancelled", cleanup={"verified": True})
        self.assertEqual(self.client.get(f"{self.base_url}{cid}/").data["status"], "CANCELLED")

    def test_cleanup_failure_exposes_intervention_required_and_blocks_completion(self):
        cid = self._create_campaign(
            max_total_attempts=1,
            max_attempts_per_test=1,
            approved_fault_config={"fault_type": "network_delay", "target": "api", "parameters": {"duration": 10, "latency_ms": 100}},
        ).data["id"]
        self.client.post(f"{self.base_url}{cid}/start/")
        disp = self.client.post(f"{self.base_url}{cid}/dispatch/", {"runner_uid": "r1"}, format="json").data
        res = self._ack_and_submit(cid, disp, status="passed", cleanup={"verified": False, "error": "tc failed"})
        self.assertEqual(res.data["campaign_status"], "CLEANING_UP")
        self.assertEqual(res.data["cleanup_status"], "intervention_required")

        # Cannot resume or silently complete until cleanup is verified
        ver = self.client.post(
            f"{self.base_url}{cid}/cleanup/verify/",
            {"fault_lease_id": disp["fault_lease_id"], "verified": True, "runner_uid": "r1"},
            format="json",
        )
        self.assertEqual(ver.status_code, 200)
        self.assertEqual(ver.data["campaign_status"], "COMPLETED")
        self.assertEqual(ver.data["cleanup_status"], "verified")

    def test_safety_controls_production_block_fault_bounds_and_emergency_stop(self):
        # Production disabled by default
        prod = self._create_campaign(environment="production")
        self.client.post(f"{self.base_url}{prod.data['id']}/start/")
        self.assertEqual(self.client.post(f"{self.base_url}{prod.data['id']}/validate/").status_code, 400)

        # Excessive fault duration rejected
        bad_fault = self._create_campaign(
            approved_fault_config={"fault_type": "network_delay", "target": "api", "parameters": {"duration": 290, "latency_ms": 200}},
        )
        self.assertEqual(self.client.post(f"{self.base_url}{bad_fault.data['id']}/validate/").status_code, 400)

        # Emergency stop aborts running campaign
        cid = self._create_campaign().data["id"]
        self.client.post(f"{self.base_url}{cid}/start/")
        em = self.client.post(f"{self.base_url}{cid}/emergency-stop/", {"reason": "Manual kill switch"}, format="json")
        self.assertEqual(em.status_code, 200)
        self.assertEqual(em.data["status"], "SAFETY_ABORTED")
        self.assertTrue(em.data["emergency_stopped"])

    def test_lease_expiration_heartbeat_staleness_and_stale_worker_fencing(self):
        cid = self._create_campaign(
            approved_fault_config={"fault_type": "network_delay", "target": "api", "parameters": {"duration": 10, "latency_ms": 200}},
        ).data["id"]
        self.client.post(f"{self.base_url}{cid}/start/")
        disp = self.client.post(f"{self.base_url}{cid}/dispatch/", {"runner_uid": "crash-runner"}, format="json").data

        # Simulate worker crash & heartbeat expiration
        ExecutionAttempt.objects.filter(attempt_uid=disp["attempt_uid"]).update(
            lease_expires_at=timezone.now() - timedelta(seconds=10)
        )
        CampaignRunner.objects.filter(runner_uid="crash-runner").update(
            last_heartbeat_at=timezone.now() - timedelta(seconds=120)
        )
        rec = self.client.post(f"{self.base_url}reconcile/").data
        self.assertEqual(rec["expired_attempts"], 1)
        self.assertEqual(rec["stale_runners"], 1)
        self.assertEqual(rec["flagged_faults"], 1)

        # Stale worker returning late is fenced with 409
        late = self.client.post(
            f"{self.base_url}{cid}/attempts/{disp['attempt_uid']}/result/",
            {
                "lease_token": disp["lease_token"],
                "digest": disp["digest"],
                "commit": "a" * 40,
                "dirty": False,
                "request_id": str(uuid.uuid4()),
                "status": "passed",
                "output": "late",
                "duration_ms": 10,
            },
            format="json",
        )
        self.assertEqual(late.status_code, 409)

        # Campaign does not blindly redispatch fault until cleanup is verified
        blocked = self.client.post(f"{self.base_url}{cid}/dispatch/", {"runner_uid": "healthy-runner"}, format="json").data
        self.assertEqual(blocked["action"], "cleanup_required")

    def test_campaign_timeout_and_budget_bounds_and_invalid_transitions(self):
        cid = self._create_campaign(max_total_attempts=1, max_attempts_per_test=1).data["id"]
        campaign = TestingCampaign.objects.get(pk=cid)
        with self.assertRaises(InvalidStateTransition):
            transition_campaign(cid, TestingCampaign.Status.PAUSED)

        self.client.post(f"{self.base_url}{cid}/start/")
        TestingCampaign.objects.filter(pk=cid).update(deadline_at=timezone.now() - timedelta(seconds=5))
        disp = self.client.post(f"{self.base_url}{cid}/dispatch/", {"runner_uid": "r1"}, format="json").data
        self.assertEqual(disp["action"], "stop")
        self.assertEqual(disp["campaign_status"], "TIMED_OUT")

        # Direct budget reservation past max_total_attempts raises BudgetExhaustedError
        cid2 = self._create_campaign(max_total_attempts=1, max_attempts_per_test=2).data["id"]
        self.client.post(f"{self.base_url}{cid2}/start/")
        c2 = TestingCampaign.objects.get(pk=cid2)
        item = c2.items.first()
        mgr = ExecutionBudgetManager()
        mgr.reserve_attempt(c2.pk, item.pk)
        with self.assertRaises(BudgetExhaustedError):
            mgr.reserve_attempt(c2.pk, item.pk)

    def test_unapproved_test_and_unauthorized_project_access_blocked(self):
        # Tamper approval source
        ApprovedRegressionTest.objects.filter(pk=self.app1.pk).update(source="def hacked(): pass\n")
        bad = self._create_campaign()
        self.assertEqual(bad.status_code, 400)

        # Other user's project approval rejected
        other_proj = Project.objects.create(owner=self.other, title="Other", connection_code="NR-OTH")
        other_url = f"/api/project/{other_proj.pk}/campaigns/"
        self.assertEqual(self.client.get(other_url).status_code, 403)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(self.base_url).status_code, 403)
        self.assertEqual(self._create_campaign().status_code, 403)

    def test_live_pytest_execution_integration_pipeline(self):
        """Live integration test executing real pytest against an approved fixture & campaign APIs."""
        import os
        import subprocess
        import sys
        import tempfile
        import xml.etree.ElementTree as ET

        draft3 = RegressionTestDraft.objects.create(
            fault=self.fault, criterion_index=1, evidence={"criterion_expected": "fallback"}, content={"assertion": "Return fallback"}
        )
        pilot_url = f"/api/project/{self.project.pk}/faults/{self.fault.pk}/test-drafts/1/pilot/"
        preview = self.client.post(
            pilot_url,
            {"intent": "preview", "revision": 1, "fixture": "noir_observation", "field": "mode", "expected": "fallback"},
            format="json",
        )
        self.assertEqual(preview.status_code, 200)
        digest = preview.data["digest"]
        app_resp = self.client.post(
            pilot_url,
            {"intent": "approve", "revision": 1, "fixture": "noir_observation", "field": "mode", "expected": "fallback", "digest": digest},
            format="json",
        )
        self.assertEqual(app_resp.status_code, 200)
        approved = ApprovedRegressionTest.objects.get(draft=draft3, digest=digest)

        cid = self._create_campaign(
            name="Live Pytest Campaign",
            max_total_attempts=2,
            max_attempts_per_test=2,
            items=[{"approval_id": approved.pk, "mandatory": True, "max_attempts": 2}],
        ).data["id"]
        self.client.post(f"{self.base_url}{cid}/start/")

        with tempfile.TemporaryDirectory() as tmpdir:
            conftest = os.path.join(tmpdir, "conftest.py")
            with open(conftest, "w", encoding="utf-8") as fh:
                fh.write("import pytest\n\n@pytest.fixture\ndef noir_observation():\n    return {'mode': 'fallback'}\n")
            test_file = os.path.join(tmpdir, f"test_noir_draft_{draft3.pk}_r1.py")
            with open(test_file, "w", encoding="utf-8") as fh:
                fh.write(approved.source)

            for _ in range(2):
                disp = self.client.post(f"{self.base_url}{cid}/dispatch/", {"runner_uid": "live-pytest"}, format="json").data
                self.assertEqual(disp["action"], "execute")
                self.client.post(
                    f"{self.base_url}{cid}/attempts/{disp['attempt_uid']}/ack/",
                    {"lease_token": disp["lease_token"], "runner_uid": "live-pytest"},
                    format="json",
                )
                junit_path = os.path.join(tmpdir, "junit.xml")
                proc = subprocess.run(
                    [sys.executable, "-m", "pytest", f"{test_file}::{disp['test_id']}", f"--junitxml={junit_path}"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                root = ET.parse(junit_path).getroot()
                case = root.find(".//testcase")
                self.assertIsNotNone(case)
                self.assertIsNone(case.find("failure"))

                res = self.client.post(
                    f"{self.base_url}{cid}/attempts/{disp['attempt_uid']}/result/",
                    {
                        "lease_token": disp["lease_token"],
                        "digest": hashlib.sha256(open(test_file, "rb").read()).hexdigest(),
                        "commit": "a" * 40,
                        "dirty": False,
                        "request_id": str(uuid.uuid4()),
                        "status": "passed",
                        "output": proc.stdout[-500:],
                        "duration_ms": 50,
                    },
                    format="json",
                )
                self.assertEqual(res.status_code, 201)

        report = self.client.get(f"{self.base_url}{cid}/report/").data
        self.assertEqual(report["status"], "COMPLETED")
        self.assertEqual(report["budget_utilization"]["attempts_completed"], 2)
        self.assertEqual(report["summary"]["tests_passed"], 1)

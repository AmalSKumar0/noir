"""Tests for Phase 10 Noir Lab: real variants, fault scenarios, dataset building, leakage checks, and APIs."""

import json

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from apps.projects.models import Project, TestRun

from apps.lab.dataset_builder import LabDatasetBuilder, validate_records_no_leakage
from apps.lab.models import LabDatasetVersion, LabExperimentRun
from apps.lab.runner import LabExperimentRunner

User = get_user_model()


@override_settings(SECURE_SSL_REDIRECT=False)
class NoirLabTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="labowner",
            email="labowner@example.com",
            password="StrongPassword123!",
        )
        self.other = User.objects.create_user(
            username="labother",
            email="labother@example.com",
            password="StrongPassword123!",
        )
        self.project = Project.objects.create(
            title="noir-lab-project",
            description="Noir Lab test project",
            architecture="monolith",
            owner=self.owner,
        )
        self.other_project = Project.objects.create(
            title="other-lab-project",
            description="Other project",
            architecture="monolith",
            owner=self.other,
        )
        self.client.force_authenticate(user=self.owner)

    def test_breakpoint_campaign_boundary_and_evidence(self):
        resp = self.client.post(f"/api/project/{self.project.pk}/lab/breakpoint/", {}, format="json")
        self.assertEqual(resp.status_code, 201, resp.data)
        report = resp.data
        self.assertEqual(report["outcome"], "boundary_found")
        self.assertEqual((report["highest_passing_delay_ms"], report["lowest_failing_delay_ms"]), (130, 140))
        self.assertTrue(report["requires_combination_in_trials"])
        self.assertTrue(all(t["recovery"]["latency_ms"] == 2 for s in report["steps"] for t in s["trials"]))
        run = TestRun.objects.get(pk=report["run_id"], project=self.project, executor=self.owner)
        self.assertEqual(json.loads(run.logs)["steps"], report["steps"])

    def test_breakpoint_campaign_validates_and_stops(self):
        url = f"/api/project/{self.project.pk}/lab/breakpoint/"
        for options, outcome in (
            ({"limit_ms": 500}, "no_failure_observed"),
            ({"workers": 4}, "control_failed"),
            ({"limit_ms": 1}, "baseline_failed"),
            ({"variant": "defective_incomplete_recovery"}, "recovery_failed"),
        ):
            with self.subTest(options=options):
                self.assertEqual(self.client.post(url, options, format="json").data["outcome"], outcome)
        self.assertEqual(self.client.post(url, {"max_delay_ms": 31}, format="json").status_code, 400)
        self.assertEqual(TestRun.objects.filter(project=self.project).count(), 4)

    def test_production_environment_is_rejected(self):
        with self.assertRaises(ValueError):
            LabExperimentRunner().execute_matrix(
                project=self.project,
                user=self.owner,
                profile_name="smoke",
                environment="production",
            )

        resp = self.client.post(
            f"/api/project/{self.project.id}/lab/campaigns/",
            {"profile": "smoke", "environment": "production-us"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_real_lab_variants_produce_labeled_sequences_and_clean_dataset(self):
        result = LabExperimentRunner().execute_matrix(
            project=self.project,
            user=self.owner,
            variants=[
                "healthy_v1",
                "defective_no_fallback",
                "defective_memory_leak",
                "defective_intermittent_timeout",
                "defective_incomplete_recovery",
            ],
            scenarios=["cache_unavailable", "network_packet_loss", "resource_memory_pressure"],
            attempts_per_sequence=3,
            requests_per_attempt=4,
            seed=101,
            environment="lab-local",
        )
        self.assertEqual(result["runs_executed"], 45)
        self.assertGreater(result["passed_runs"], 0)
        self.assertGreater(result["failed_runs"], 0)

        healthy_cache = LabExperimentRun.objects.filter(
            project=self.project,
            variant="healthy_v1",
            scenario_id="cache_unavailable",
        )
        self.assertTrue(all(r.assertion_passed for r in healthy_cache))

        defective_cache = LabExperimentRun.objects.filter(
            project=self.project,
            variant="defective_no_fallback",
            scenario_id="cache_unavailable",
        )
        self.assertTrue(any(not r.assertion_passed for r in defective_cache))

        # Final attempts in each sequence must remain censored
        final_attempts = LabExperimentRun.objects.filter(project=self.project, attempt_number=3)
        self.assertEqual(final_attempts.count(), 15)
        self.assertTrue(all(r.label_censored and r.next_attempt_failure_label is None for r in final_attempts))

        prior_attempts = LabExperimentRun.objects.filter(project=self.project, attempt_number__lt=3)
        self.assertTrue(all((not r.label_censored) and r.next_attempt_failure_label in (0, 1) for r in prior_attempts))

        dataset = LabDatasetBuilder().build_dataset(
            project=self.project,
            user=self.owner,
            name="noir-lab-core",
            environment="lab-local",
            seed=101,
            unseen_variant="defective_incomplete_recovery",
        )
        self.assertTrue(dataset.leakage_check_passed)
        self.assertEqual(dataset.leakage_violations, [])
        self.assertEqual(dataset.record_count, 45)
        self.assertGreater(len(dataset.partitions["train"]), 0)
        self.assertGreater(len(dataset.partitions["test"]), 0)
        self.assertGreater(len(dataset.partitions["unseen_variant"]), 0)
        self.assertTrue(dataset.checksum_sha256)

        jsonl_export = LabDatasetBuilder().export_dataset(dataset, fmt="jsonl")
        self.assertEqual(len(jsonl_export.strip().splitlines()), 45)

        csv_export = LabDatasetBuilder().export_dataset(dataset, fmt="csv")
        self.assertIn("sequence_group_id", csv_export)
        self.assertIn("next_attempt_failure", csv_export)

    def test_leakage_validator_detects_split_groups_and_forbidden_features(self):
        records = [
            {
                "lab_run_id": 1,
                "sequence_group_id": "seq-1",
                "features": {"variant": "defective_no_fallback"},
            },
            {
                "lab_run_id": 2,
                "sequence_group_id": "seq-1",
                "features": {"attempt_number": 2},
            },
        ]
        violations = validate_records_no_leakage(records, {"train": [1], "test": [2]})
        self.assertTrue(any("Leaky metadata keys" in v for v in violations))
        self.assertTrue(any("split across multiple partitions" in v for v in violations))

    def test_lab_endpoints_and_project_isolation(self):
        scenarios_resp = self.client.get(f"/api/project/{self.project.id}/lab/scenarios/")
        self.assertEqual(scenarios_resp.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(scenarios_resp.data["variants"]), 5)
        self.assertGreaterEqual(len(scenarios_resp.data["scenarios"]), 6)

        run_resp = self.client.post(
            f"/api/project/{self.project.id}/lab/campaigns/",
            {"profile": "smoke", "seed": 7},
            format="json",
        )
        self.assertEqual(run_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(run_resp.data["runs_executed"], 8)

        ds_resp = self.client.post(
            f"/api/project/{self.project.id}/lab/datasets/",
            {"name": "smoke-ds", "environment": "lab-local", "seed": 7},
            format="json",
        )
        self.assertEqual(ds_resp.status_code, status.HTTP_201_CREATED)
        ds_id = ds_resp.data["id"]

        val_resp = self.client.post(
            f"/api/project/{self.project.id}/lab/datasets/{ds_id}/validate/",
            {},
            format="json",
        )
        self.assertEqual(val_resp.status_code, status.HTTP_200_OK)
        self.assertTrue(val_resp.data["leakage_check_passed"])

        exp_resp = self.client.get(
            f"/api/project/{self.project.id}/lab/datasets/{ds_id}/export/?export_format=csv"
        )
        self.assertEqual(exp_resp.status_code, status.HTTP_200_OK)
        self.assertIn("lab_run_id", exp_resp.data["content"])

        # Cross-project isolation
        self.client.force_authenticate(user=self.other)
        forbidden_resp = self.client.get(f"/api/project/{self.project.id}/lab/datasets/")
        self.assertEqual(forbidden_resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_bad_matrix_rejected_before_execution(self):
        url = f"/api/project/{self.project.pk}/lab/campaigns/"
        for payload in ({"variants": ["healthy_v1"] * 12}, {"profile": "unknown"}, {"scenarios": 12}, {"seed": "invalid"}):
            self.assertEqual(self.client.post(url, payload, format="json").status_code, 400)
        self.assertFalse(LabExperimentRun.objects.exists())

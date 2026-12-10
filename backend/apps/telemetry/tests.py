import hashlib
import http.server
import json
import threading
import time
import urllib.request
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.projects.models import FaultInjection, Project, TestRun
from apps.telemetry.contracts import DataQualityStatus, normalize_measurement
from apps.telemetry.features import TemporalFeatureExtractor
from apps.telemetry.models import (
    ExecutionTelemetrySummary,
    TelemetryObservation,
)


class TelemetryUnitAndPipelineTests(APITestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="obs_owner", email="obs@example.com")
        self.other = get_user_model().objects.create_user(username="obs_other", email="other@example.com")
        self.project = Project.objects.create(owner=self.owner, title="Telemetry", connection_code="NR-TEL")
        self.other_project = Project.objects.create(owner=self.other, title="OtherTel", connection_code="NR-OTEL")
        self.run1 = TestRun.objects.create(
            project=self.project,
            executor=self.owner,
            suite_name="test_checkout_fallback",
            status="passed",
            duration_ms=40,
            environment="staging",
            commit="a" * 40,
        )
        self.run2 = TestRun.objects.create(
            project=self.project,
            executor=self.owner,
            suite_name="test_checkout_fallback",
            status="failed",
            duration_ms=110,
            environment="staging",
            commit="a" * 40,
        )
        self.base_url = f"/api/project/{self.project.pk}/telemetry/"
        self.client.force_authenticate(self.owner)

    def test_unit_normalization_and_distinguishing_zero_from_unavailable_and_invalid(self):
        self.assertEqual(normalize_measurement("response_latency_ms", 0.25, "s")[:3], (250.0, "ms", DataQualityStatus.MEASURED))
        self.assertEqual(normalize_measurement("target_memory_mb", 10485760, "bytes")[:3], (10.0, "mb", DataQualityStatus.MEASURED))
        self.assertEqual(normalize_measurement("error_rate_percent", 0.0, "percent")[:3], (0.0, "percent", DataQualityStatus.MEASURED))
        self.assertEqual(normalize_measurement("error_rate_percent", None, "percent")[2], DataQualityStatus.UNAVAILABLE)
        self.assertEqual(normalize_measurement("response_latency_ms", -5, "ms")[2], DataQualityStatus.INVALID)
        self.assertEqual(normalize_measurement("response_latency_ms", float("nan"), "ms")[2], DataQualityStatus.INVALID)
        self.assertEqual(normalize_measurement("response_latency_ms", 10, "parsecs")[2], DataQualityStatus.INVALID)

    def test_ingest_idempotency_out_of_order_redaction_and_otel(self):
        now = timezone.now()
        payload = {
            "run_id": self.run1.pk,
            "observations": [
                {
                    "idempotency_key": "k1",
                    "metric_name": "response_latency_ms",
                    "value": 0.05,
                    "unit": "s",
                    "event_timestamp": (now - timedelta(seconds=10)).isoformat(),
                    "window": "during_fault",
                    "source": "http_probe",
                    "attributes": {
                        "http.status_code": 200,
                        "secret_token": "should-be-dropped-not-allowlisted",
                        "service.name": "api-https://internal.secret/path",
                    },
                },
                {
                    "idempotency_key": "k2",
                    "metric_name": "target_cpu_percent",
                    "value": None,
                    "unit": "percent",
                    "quality_status": "UNAVAILABLE",
                    "event_timestamp": (now + timedelta(minutes=5)).isoformat(),  # future clock skew
                    "window": "during_fault",
                },
                {
                    "idempotency_key": "k3",
                    "metric_name": "runner_memory_mb",
                    "value": 0.0,
                    "unit": "mb",
                    "event_timestamp": (now - timedelta(seconds=20)).isoformat(),
                    "window": "baseline",
                    "source": "runner_host",
                },
            ],
            "logs": [
                {
                    "timestamp": now.isoformat(),
                    "severity": "ERROR",
                    "component": "checkout",
                    "message": "Authorization: Bearer secret-abc-123 failed for user@example.com",
                    "trace_id": "trace-123",
                }
            ],
            "windows": [
                {
                    "window_name": "baseline",
                    "started_at": (now - timedelta(seconds=30)).isoformat(),
                    "ended_at": (now - timedelta(seconds=15)).isoformat(),
                    "latencies_ms": [12.0, 14.0, 15.0],
                    "error_rate_percent": 0.0,
                }
            ],
            "otel": {
                "resourceSpans": [
                    {
                        "resource": {"attributes": [{"key": "service.name", "value": {"stringValue": "checkout"}}]},
                        "scopeSpans": [
                            {
                                "spans": [
                                    {
                                        "traceId": "t1",
                                        "spanId": "s1",
                                        "name": "GET /pay",
                                        "startTimeUnixNano": 1_700_000_000_000_000_000,
                                        "endTimeUnixNano": 1_700_000_000_050_000_000,
                                        "status": {"code": "ERROR", "message": "timeout"},
                                    }
                                ]
                            }
                        ],
                    }
                ]
            },
        }
        res = self.client.post(self.base_url + "ingest/", payload, format="json")
        self.assertEqual(res.status_code, 201, res.data)
        self.assertEqual(res.data["persisted_observations"], 4)
        self.assertEqual(res.data["unavailable_observations"], 1)
        self.assertEqual(res.data["persisted_logs"], 2)
        self.assertEqual(res.data["windows_recorded"], 1)

        # Duplicate submission is idempotent
        dup = self.client.post(self.base_url + "ingest/", {"run_id": self.run1.pk, "observations": payload["observations"]}, format="json")
        self.assertEqual(dup.status_code, 201)
        self.assertEqual(dup.data["duplicate_observations"], 3)

        detail = self.client.get(f"{self.base_url}runs/{self.run1.pk}/").data
        # P95 must remain null when only 4 latency samples exist (< 10)
        self.assertIsNone(detail["summary"]["http_metrics"]["response_latency_ms"]["p95"])
        self.assertEqual(detail["summary"]["http_metrics"]["response_latency_ms"]["p95_status"], "INSUFFICIENT_SAMPLES")
        # Runner vs target separation & unavailable sources explicitly reported
        self.assertEqual(detail["summary"]["system_metrics"]["runner"]["memory_mb"], 0.0)
        self.assertIsNone(detail["summary"]["system_metrics"]["target"]["cpu_percent"])
        self.assertIn("database_metrics", detail["summary"]["unavailable_sources"])
        # Secret redaction & attribute allowlist verified
        logs_text = json.dumps(detail["logs"])
        self.assertNotIn("secret-abc-123", logs_text)
        self.assertNotIn("user@example.com", logs_text)
        obs_attrs = json.dumps(detail["observations"])
        self.assertNotIn("should-be-dropped", obs_attrs)
        self.assertIn("Clock skew detected", obs_attrs)

    def test_baseline_comparison_and_zero_denominator_and_incompatibility(self):
        self.client.post(
            self.base_url + "ingest/",
            {
                "run_id": self.run1.pk,
                "observations": [
                    {"metric_name": "response_latency_ms", "value": 20.0, "unit": "ms"},
                    {"metric_name": "error_rate_percent", "value": 0.0, "unit": "percent"},
                    {"metric_name": "throughput_rps", "value": 0.0, "unit": "req_per_sec"},
                ],
            },
            format="json",
        )
        base_res = self.client.post(
            self.base_url + "baselines/",
            {"name": "staging-baseline", "environment": "staging", "run_ids": [self.run1.pk]},
            format="json",
        )
        self.assertEqual(base_res.status_code, 201, base_res.data)
        baseline_id = base_res.data["id"]

        run_prod = TestRun.objects.create(
            project=self.project, executor=self.owner, suite_name="test_checkout_fallback", status="passed", duration_ms=90, environment="production"
        )
        self.client.post(
            self.base_url + "ingest/",
            {
                "run_id": run_prod.pk,
                "observations": [
                    {"metric_name": "response_latency_ms", "value": 60.0, "unit": "ms"},
                    {"metric_name": "throughput_rps", "value": 10.0, "unit": "req_per_sec"},
                ],
            },
            format="json",
        )
        sum_prod = ExecutionTelemetrySummary.objects.get(run=run_prod)
        cmp_res = self.client.post(
            self.base_url + "baselines/",
            {"action": "compare", "summary_id": sum_prod.pk, "baseline_id": baseline_id},
            format="json",
        )
        self.assertEqual(cmp_res.status_code, 201, cmp_res.data)
        self.assertFalse(cmp_res.data["compatible_context"])
        self.assertEqual(cmp_res.data["deltas"]["absolute_latency_change_ms"], 40.0)
        # Zero baseline throughput must not divide by zero
        self.assertIsNone(cmp_res.data["deltas"]["throughput_change"]["change_pct"])

    def test_temporal_feature_extraction_prevents_future_leakage_and_reproducible_export(self):
        t0 = timezone.now() - timedelta(minutes=10)
        s1 = self.client.get(f"{self.base_url}runs/{self.run1.pk}/").data["summary"]
        s2 = self.client.get(f"{self.base_url}runs/{self.run2.pk}/").data["summary"]
        ExecutionTelemetrySummary.objects.filter(pk=s1["id"]).update(created_at=t0)
        ExecutionTelemetrySummary.objects.filter(pk=s2["id"]).update(created_at=t0 + timedelta(minutes=5))

        # Features for run1 MUST NOT see run2's future failure
        f1 = self.client.get(f"{self.base_url}features/{self.run1.pk}/").data
        self.assertEqual(f1["features"]["prior_comparable_outcomes_count"], 0.0)
        self.assertIsNone(f1["features"]["recent_failure_frequency"])

        # Features for run2 see run1's prior pass, not run2 itself
        f2 = self.client.get(f"{self.base_url}features/{self.run2.pk}/").data
        self.assertEqual(f2["features"]["prior_comparable_outcomes_count"], 1.0)
        self.assertEqual(f2["features"]["recent_failure_frequency"], 0.0)

        # Reproducible JSONL and CSV exports
        exp1 = self.client.post(self.base_url + "datasets/export/", {"export_format": "jsonl"}, format="json")
        exp2 = self.client.post(self.base_url + "datasets/export/", {"export_format": "jsonl"}, format="json")
        self.assertEqual(exp1.status_code, 201)
        self.assertEqual(exp1.data["manifest"]["digest_sha256"], exp2.data["manifest"]["digest_sha256"])

        csv_exp = self.client.post(self.base_url + "datasets/export/", {"export_format": "csv"}, format="json")
        self.assertEqual(csv_exp.status_code, 201)
        self.assertIn("observed_outcome", csv_exp.data["content"])

    def test_cross_project_isolation_and_batch_limits(self):
        # Oversized batch rejected
        big = {"observations": [{"metric_name": "m", "value": 1, "unit": "count"} for _ in range(501)]}
        self.assertEqual(self.client.post(self.base_url + "ingest/", big, format="json").status_code, 400)

        # Cross-project run_id rejected
        other_run = TestRun.objects.create(project=self.other_project, executor=self.other, suite_name="x", status="passed")
        self.assertEqual(self.client.post(self.base_url + "ingest/", {"run_id": other_run.pk}, format="json").status_code, 404)

        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(self.base_url + "quality/").status_code, 403)
        self.assertEqual(self.client.get(f"{self.base_url}runs/{self.run1.pk}/").status_code, 403)
        self.assertEqual(self.client.post(self.base_url + "datasets/export/", {"export_format": "jsonl"}, format="json").status_code, 403)

    def test_live_http_app_probe_telemetry_and_measured_overhead(self):
        """Live integration test probing a local HTTP server and measuring telemetry ingestion overhead."""
        class _Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"status":"ok"}')

            def log_message(self, format, *args):
                return

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            port = server.server_address[1]
            latencies = []
            observations = []
            w_start = timezone.now()
            for idx in range(10):
                t0 = time.perf_counter()
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as resp:
                    _ = resp.read()
                    code = resp.status
                dt_ms = round((time.perf_counter() - t0) * 1000.0, 3)
                latencies.append(dt_ms)
                observations.append({
                    "idempotency_key": f"live-probe-{idx}",
                    "metric_name": "response_latency_ms",
                    "value": dt_ms,
                    "unit": "ms",
                    "event_timestamp": timezone.now().isoformat(),
                    "window": "baseline",
                    "source": "http_probe",
                    "attributes": {"http.status_code": code, "probe.endpoint": "/health"},
                })
            w_end = timezone.now()

            ingest_t0 = time.perf_counter()
            res = self.client.post(
                self.base_url + "ingest/",
                {
                    "run_id": self.run1.pk,
                    "observations": observations,
                    "windows": [
                        {
                            "window_name": "baseline",
                            "started_at": w_start.isoformat(),
                            "ended_at": w_end.isoformat(),
                            "latencies_ms": latencies,
                            "error_rate_percent": 0.0,
                        }
                    ],
                },
                format="json",
            )
            ingest_ms = (time.perf_counter() - ingest_t0) * 1000.0
            self.assertEqual(res.status_code, 201)
            self.assertEqual(res.data["persisted_observations"], 10)
            detail = self.client.get(f"{self.base_url}runs/{self.run1.pk}/").data
            # With 10 real probe samples, p95 MUST be available!
            self.assertEqual(detail["summary"]["http_metrics"]["response_latency_ms"]["p95_status"], "AVAILABLE")
            self.assertIsNotNone(detail["summary"]["http_metrics"]["response_latency_ms"]["p95"])
            print(f"[Telemetry Overhead Benchmark] 10-probe batch ingest duration: {ingest_ms:.2f} ms")
        finally:
            server.shutdown()
            server.server_close()

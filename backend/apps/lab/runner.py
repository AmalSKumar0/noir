"""Executes isolated Noir Lab experiments using real application variants, scenarios, and Phase 9 telemetry."""

import json
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from django.conf import settings
from django.utils import timezone

from apps.projects.models import TestCaseResult, TestRun
from apps.telemetry.contracts import ObservationWindow
from apps.telemetry.features import TemporalFeatureExtractor
from apps.telemetry.pipeline import TelemetryIngestionPipeline

from .models import LabExperimentRun

LAB_DIR = Path(settings.BASE_DIR).parent / "noir-lab"

EXECUTION_PROFILES: Dict[str, Dict[str, Any]] = {
    "smoke": {
        "variants": ["healthy_v1", "defective_no_fallback"],
        "scenarios": ["network_dependency_delay", "cache_unavailable"],
        "attempts_per_sequence": 2,
        "requests_per_attempt": 4,
        "workload_profile": "steady",
    },
    "development": {
        "variants": ["healthy_v1", "defective_no_fallback", "defective_memory_leak", "defective_intermittent_timeout", "defective_incomplete_recovery"],
        "scenarios": ["cache_unavailable", "db_connection_interruption", "network_packet_loss", "resource_memory_pressure", "recovery_after_fault_removal"],
        "attempts_per_sequence": 4,
        "requests_per_attempt": 6,
        "workload_profile": "steady",
    },
    "extended": {
        "variants": ["healthy_v1", "defective_no_fallback", "defective_memory_leak", "defective_excessive_retries", "defective_incomplete_recovery", "defective_intermittent_timeout"],
        "scenarios": ["db_connection_interruption", "cache_unavailable", "network_dependency_delay", "network_packet_loss", "resource_memory_pressure", "worker_delayed_processing", "recovery_after_fault_removal"],
        "attempts_per_sequence": 5,
        "requests_per_attempt": 8,
        "workload_profile": "bursty",
    },
}


def load_lab_modules():
    lab_path = str(LAB_DIR)
    if lab_path not in sys.path:
        sys.path.insert(0, lab_path)
    from applications.shop_service import VARIANT_DEFINITIONS, create_lab_server
    from scenarios.library import SCENARIOS
    from workloads.generator import run_workload

    return VARIANT_DEFINITIONS, create_lab_server, SCENARIOS, run_workload


def _http_post_json(url: str, body: Dict[str, Any], timeout: float = 2.0) -> Dict[str, Any]:
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _http_get_json(url: str, timeout: float = 2.0) -> tuple:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        try:
            data = json.loads(err.read().decode("utf-8"))
        except Exception:
            data = {}
        return err.code, data


class LabExperimentRunner:
    """Runs real Noir Lab variants + fault scenarios + workloads and records Phase 9 telemetry."""

    def execute_matrix(
        self,
        project,
        user,
        profile_name: str = "smoke",
        variants: Optional[Sequence[str]] = None,
        scenarios: Optional[Sequence[str]] = None,
        attempts_per_sequence: Optional[int] = None,
        requests_per_attempt: Optional[int] = None,
        workload_profile: Optional[str] = None,
        state_reset_between_attempts: bool = False,
        seed: int = 42,
        environment: str = "lab-local",
    ) -> Dict[str, Any]:
        if "prod" in (environment or "").lower():
            raise ValueError("Noir Lab experiments cannot target production environments.")

        VARIANT_DEFINITIONS, create_lab_server, SCENARIOS, run_workload = load_lab_modules()
        if profile_name not in EXECUTION_PROFILES:
            raise ValueError("Unknown Noir Lab execution profile.")
        cfg = EXECUTION_PROFILES[profile_name]
        chosen_variants = list(variants or cfg["variants"])
        chosen_scenarios = list(scenarios or cfg["scenarios"])
        attempts = max(1, min(int(attempts_per_sequence or cfg["attempts_per_sequence"]), 10))
        req_count = max(2, min(int(requests_per_attempt or cfg["requests_per_attempt"]), 20))
        w_profile = workload_profile or cfg["workload_profile"]

        if (len(chosen_variants) > len(VARIANT_DEFINITIONS) or len(chosen_scenarios) > len(SCENARIOS)
                or not all(isinstance(v, str) for v in chosen_variants + chosen_scenarios)
                or len(set(chosen_variants)) != len(chosen_variants)
                or len(set(chosen_scenarios)) != len(chosen_scenarios)):
            raise ValueError("Specify each supported variant and scenario at most once.")
        for v in chosen_variants:
            if v not in VARIANT_DEFINITIONS:
                raise ValueError(f"Unsupported Noir Lab variant '{v}'.")
        for s in chosen_scenarios:
            if s not in SCENARIOS:
                raise ValueError(f"Unsupported Noir Lab scenario '{s}'.")

        pipeline = TelemetryIngestionPipeline()
        extractor = TemporalFeatureExtractor()
        created_runs: List[LabExperimentRun] = []

        for v_idx, variant in enumerate(chosen_variants):
            variant_meta = VARIANT_DEFINITIONS[variant]
            server, state = create_lab_server(variant=variant, host="127.0.0.1", port=0, seed=seed + v_idx)
            port = server.server_address[1]
            base_url = f"http://127.0.0.1:{port}"
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()

            try:
                for s_idx, scenario_id in enumerate(chosen_scenarios):
                    scenario = SCENARIOS[scenario_id]
                    seq_group = f"lab-{variant}-{scenario_id}-{uuid.uuid4().hex[:8]}"
                    seq_records: List[LabExperimentRun] = []

                    if state_reset_between_attempts:
                        _http_post_json(f"{base_url}/__lab/reset", {})

                    for attempt_num in range(1, attempts + 1):
                        if state_reset_between_attempts and attempt_num > 1:
                            _http_post_json(f"{base_url}/__lab/reset", {})

                        pred_ts = timezone.now()
                        prior_features = extractor.extract(
                            project=project,
                            prediction_timestamp=pred_ts,
                            test_id=f"lab::{scenario_id}",
                            environment=environment,
                            fault_config={"fault_type": scenario["fault_type"], "parameters": scenario["parameters"]},
                        )

                        attempt_seed = seed + (v_idx * 100) + (s_idx * 20) + attempt_num
                        t_attempt_start = time.perf_counter()

                        # 1. Baseline window
                        b_start = timezone.now()
                        baseline_wl = run_workload(
                            base_url=base_url,
                            endpoint="/health",
                            method="GET",
                            profile="steady",
                            requests_count=3,
                            seed=attempt_seed,
                        )
                        b_end = timezone.now()

                        # 2. Fault activation + during-fault workload
                        f_start = timezone.now()
                        _http_post_json(
                            f"{base_url}/__lab/fault",
                            {"fault_type": scenario["fault_type"], "parameters": scenario["parameters"]},
                        )
                        fault_wl = run_workload(
                            base_url=base_url,
                            endpoint=scenario.get("endpoint", "/external"),
                            method=scenario.get("method", "GET"),
                            profile=w_profile,
                            requests_count=req_count,
                            seed=attempt_seed + 1,
                        )
                        f_end = timezone.now()

                        # 3. Clear fault & measure recovery window
                        r_start = timezone.now()
                        _http_post_json(f"{base_url}/__lab/fault/clear", {})
                        health_code, health_body = _http_get_json(f"{base_url}/health")
                        recovery_wl = run_workload(
                            base_url=base_url,
                            endpoint=scenario.get("endpoint", "/external"),
                            method=scenario.get("method", "GET"),
                            profile="steady",
                            requests_count=3,
                            seed=attempt_seed + 2,
                        )
                        r_end = timezone.now()
                        duration_ms = int(round((time.perf_counter() - t_attempt_start) * 1000.0))

                        # Evaluate observable assertions (independent of variant name!)
                        health_ok = health_code == 200 and bool(health_body.get("healthy"))
                        error_rate = fault_wl.get("error_rate_percent") or 0.0
                        post_rec_error_rate = recovery_wl.get("error_rate_percent") or 0.0
                        assertion_passed = (error_rate == 0.0) and health_ok and (post_rec_error_rate == 0.0)
                        outcome = "passed" if assertion_passed else "failed"

                        recovery_label = "successful" if (health_ok and post_rec_error_rate == 0.0) else "failed"
                        if scenario["category"] == "recovery" and not health_ok:
                            recovery_label = "failed"

                        anomaly_label = (
                            "normal"
                            if (assertion_passed and not variant_meta["is_defective"])
                            else ("abnormal" if (not assertion_passed or variant == "defective_memory_leak") else "normal")
                        )
                        failure_class = scenario["ground_truth_category"] if not assertion_passed else "none"

                        run = TestRun.objects.create(
                            project=project,
                            executor=user,
                            suite_name=f"lab::{scenario_id}",
                            status=outcome,
                            command=f"noir lab run {scenario_id} --variant {variant}",
                            total_tests=1,
                            passed_tests=int(assertion_passed),
                            failed_tests=int(not assertion_passed),
                            duration_ms=duration_ms,
                            commit="0" * 40,
                            environment=environment,
                            series=seq_group,
                            attempt=attempt_num,
                            logs=f"variant={variant} err={error_rate}% rec_err={post_rec_error_rate}% health={health_code}",
                        )
                        TestCaseResult.objects.create(
                            run=run,
                            test_id=f"lab::{scenario_id}",
                            outcome=outcome,
                            message=run.logs,
                            duration_ms=duration_ms,
                        )

                        app_metrics = fault_wl.get("app_metrics") or {}
                        obs_batch = [
                            {
                                "idempotency_key": f"{seq_group}:{attempt_num}:err",
                                "metric_name": "error_rate_percent",
                                "value": error_rate,
                                "unit": "percent",
                                "event_timestamp": f_end.isoformat(),
                                "window": ObservationWindow.DURING_FAULT,
                                "source": "http_probe",
                            },
                            {
                                "idempotency_key": f"{seq_group}:{attempt_num}:tp",
                                "metric_name": "throughput_rps",
                                "value": fault_wl.get("throughput_rps"),
                                "unit": "req_per_sec",
                                "event_timestamp": f_end.isoformat(),
                                "window": ObservationWindow.DURING_FAULT,
                                "source": "http_probe",
                            },
                            {
                                "idempotency_key": f"{seq_group}:{attempt_num}:to",
                                "metric_name": "timeout_count",
                                "value": fault_wl.get("timeout_count", 0),
                                "unit": "count",
                                "event_timestamp": f_end.isoformat(),
                                "window": ObservationWindow.DURING_FAULT,
                                "source": "http_probe",
                            },
                            {
                                "idempotency_key": f"{seq_group}:{attempt_num}:mem",
                                "metric_name": "target_memory_mb",
                                "value": app_metrics.get("memory_mb"),
                                "unit": "mb",
                                "event_timestamp": r_end.isoformat(),
                                "window": ObservationWindow.RECOVERY,
                                "source": "target_app",
                            },
                            {
                                "idempotency_key": f"{seq_group}:{attempt_num}:rec",
                                "metric_name": "recovery_time_seconds",
                                "value": round((r_end - r_start).total_seconds(), 4),
                                "unit": "s",
                                "event_timestamp": r_end.isoformat(),
                                "window": ObservationWindow.RECOVERY,
                                "source": "http_probe",
                            },
                        ]
                        for l_idx, lat in enumerate(fault_wl.get("latencies_ms") or []):
                            obs_batch.append({
                                "idempotency_key": f"{seq_group}:{attempt_num}:lat:{l_idx}",
                                "metric_name": "response_latency_ms",
                                "value": lat,
                                "unit": "ms",
                                "event_timestamp": f_end.isoformat(),
                                "window": ObservationWindow.DURING_FAULT,
                                "source": "http_probe",
                            })

                        pipeline.ingest_batch(
                            project=project,
                            run=run,
                            payload={
                                "observations": obs_batch,
                                "windows": [
                                    {
                                        "window_name": ObservationWindow.BASELINE,
                                        "started_at": b_start.isoformat(),
                                        "ended_at": b_end.isoformat(),
                                        "latencies_ms": baseline_wl.get("latencies_ms") or [],
                                        "error_rate_percent": baseline_wl.get("error_rate_percent"),
                                    },
                                    {
                                        "window_name": ObservationWindow.DURING_FAULT,
                                        "started_at": f_start.isoformat(),
                                        "ended_at": f_end.isoformat(),
                                        "latencies_ms": fault_wl.get("latencies_ms") or [],
                                        "error_rate_percent": error_rate,
                                        "throughput_rps": fault_wl.get("throughput_rps"),
                                        "timeout_count": fault_wl.get("timeout_count"),
                                    },
                                    {
                                        "window_name": ObservationWindow.RECOVERY,
                                        "started_at": r_start.isoformat(),
                                        "ended_at": r_end.isoformat(),
                                        "latencies_ms": recovery_wl.get("latencies_ms") or [],
                                        "error_rate_percent": post_rec_error_rate,
                                    },
                                ],
                                "fault_telemetry": {
                                    "fault_type": scenario["fault_type"],
                                    "target": scenario["target_component"],
                                    "requested_parameters": scenario["parameters"],
                                    "activation_confirmed": True,
                                    "recovery_duration_s": round((r_end - r_start).total_seconds(), 4),
                                },
                            },
                        )

                        # Build clean feature snapshot strictly from prior + non-leaky runtime context
                        clean_features = dict(prior_features["features"])
                        clean_features["current_mean_latency_ms"] = fault_wl.get("mean_latency_ms")
                        clean_features["current_error_rate_percent"] = error_rate
                        clean_features["current_timeout_count"] = float(fault_wl.get("timeout_count") or 0)
                        clean_features["current_throughput_rps"] = fault_wl.get("throughput_rps")
                        clean_features["target_memory_mb"] = app_metrics.get("memory_mb")
                        clean_features["fault_type"] = scenario["fault_type"]
                        clean_features["workload_profile"] = w_profile
                        clean_features["attempt_number"] = float(attempt_num)

                        lab_rec = LabExperimentRun.objects.create(
                            project=project,
                            test_run=run,
                            scenario_id=scenario_id,
                            variant=variant,
                            environment=environment,
                            workload_profile=w_profile,
                            seed=attempt_seed,
                            sequence_group_id=seq_group,
                            attempt_number=attempt_num,
                            state_reset_between_attempts=state_reset_between_attempts,
                            execution_outcome=outcome,
                            assertion_passed=assertion_passed,
                            label_censored=True,  # updated if subsequent attempt executes
                            anomaly_label=anomaly_label,
                            failure_class=failure_class,
                            recovery_label=recovery_label,
                            ground_truth_metadata={
                                "variant": variant,
                                "is_defective_variant": variant_meta["is_defective"],
                                "known_defect_category": variant_meta["known_defect_category"],
                            },
                            feature_snapshot=clean_features,
                            prediction_timestamp=pred_ts,
                        )
                        seq_records.append(lab_rec)
                        created_runs.append(lab_rec)

                    # Assign next-attempt ground-truth failure labels within this sequence
                    for idx in range(len(seq_records) - 1):
                        nxt = seq_records[idx + 1]
                        if nxt.execution_outcome in ("passed", "failed"):
                            seq_records[idx].next_attempt_failure_label = 1 if nxt.execution_outcome == "failed" else 0
                            seq_records[idx].label_censored = False
                        else:
                            seq_records[idx].next_attempt_failure_label = None
                            seq_records[idx].label_censored = True
                        seq_records[idx].save(update_fields=["next_attempt_failure_label", "label_censored"])
            finally:
                server.shutdown()
                server.server_close()
                state.close()

        return {
            "runs_executed": len(created_runs),
            "passed_runs": sum(1 for r in created_runs if r.execution_outcome == "passed"),
            "failed_runs": sum(1 for r in created_runs if r.execution_outcome == "failed"),
            "variants": chosen_variants,
            "scenarios": chosen_scenarios,
            "run_ids": [r.test_run_id for r in created_runs],
        }

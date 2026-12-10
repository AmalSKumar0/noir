"""Versioned temporal feature extraction without future-data leakage (Phase 9)."""

import math
from datetime import datetime
from typing import Any, Dict, List, Optional

from .contracts import FEATURE_SCHEMA_VERSION
from .models import ExecutionTelemetrySummary, TelemetryBaseline

FEATURE_UNITS: Dict[str, str] = {
    "recent_failure_frequency": "ratio",
    "consecutive_successes": "count",
    "avg_execution_duration_ms": "ms",
    "latency_variation_ms": "ms",
    "baseline_latency_deviation_ms": "ms",
    "recent_timeout_frequency": "ratio",
    "memory_growth_mb": "mb",
    "cpu_utilization_variation": "percent",
    "error_rate_trend": "percent",
    "recovery_duration_s": "s",
    "fault_intensity": "numeric",
    "prior_comparable_outcomes_count": "count",
    "prior_comparable_failures_count": "count",
}


class TemporalFeatureExtractor:
    """Extracts features strictly from observations recorded before prediction_timestamp."""

    schema_version = FEATURE_SCHEMA_VERSION

    def extract(
        self,
        project,
        prediction_timestamp: datetime,
        test_id: Optional[str] = None,
        environment: Optional[str] = None,
        fault_config: Optional[Dict[str, Any]] = None,
        window_size: int = 20,
    ) -> Dict[str, Any]:
        qs = ExecutionTelemetrySummary.objects.filter(
            project=project,
            created_at__lt=prediction_timestamp,
        )
        if test_id:
            qs = qs.filter(test_id=test_id)
        if environment:
            qs = qs.filter(environment=environment)

        history = list(qs.order_by("-created_at", "-id")[:window_size])
        history.reverse()  # chronological order

        # Exclude infrastructure/cancelled outcomes when computing assertion failure frequency
        assertion_runs = [h for h in history if h.assertion_outcome in ("passed", "failed")]
        failures = [h for h in assertion_runs if h.assertion_outcome == "failed"]

        recent_failure_frequency = (
            round(len(failures) / len(assertion_runs), 4) if assertion_runs else None
        )

        consecutive_successes = 0
        for h in reversed(assertion_runs):
            if h.assertion_outcome == "passed":
                consecutive_successes += 1
            else:
                break

        durations = [float(h.duration_ms) for h in history if h.duration_ms is not None]
        avg_duration_ms = round(sum(durations) / len(durations), 3) if durations else None

        latencies = [
            float(((h.http_metrics or {}).get("response_latency_ms") or {}).get("mean"))
            for h in history
            if ((h.http_metrics or {}).get("response_latency_ms") or {}).get("mean") is not None
        ]
        latency_variation_ms = None
        if len(latencies) >= 2:
            mean_lat = sum(latencies) / len(latencies)
            latency_variation_ms = round(math.sqrt(sum((x - mean_lat) ** 2 for x in latencies) / (len(latencies) - 1)), 3)

        baseline = TelemetryBaseline.objects.filter(
            project=project,
            environment=environment or "",
            created_at__lt=prediction_timestamp,
        ).order_by("-created_at").first()

        baseline_latency_deviation_ms = None
        if baseline and latencies:
            b_lat = (baseline.stats or {}).get("mean_latency_ms")
            if b_lat is not None:
                baseline_latency_deviation_ms = round(latencies[-1] - float(b_lat), 3)

        timeouts = [1 for h in history if h.timeout_occurred]
        recent_timeout_frequency = round(len(timeouts) / len(history), 4) if history else None

        target_mems = [
            float(((h.system_metrics or {}).get("target") or {}).get("memory_mb"))
            for h in history
            if ((h.system_metrics or {}).get("target") or {}).get("memory_mb") is not None
        ]
        memory_growth_mb = round(target_mems[-1] - target_mems[0], 3) if len(target_mems) >= 2 else None

        target_cpus = [
            float(((h.system_metrics or {}).get("target") or {}).get("cpu_percent"))
            for h in history
            if ((h.system_metrics or {}).get("target") or {}).get("cpu_percent") is not None
        ]
        cpu_variation = None
        if len(target_cpus) >= 2:
            mean_cpu = sum(target_cpus) / len(target_cpus)
            cpu_variation = round(math.sqrt(sum((x - mean_cpu) ** 2 for x in target_cpus) / (len(target_cpus) - 1)), 3)

        err_rates = [
            float((h.http_metrics or {}).get("error_rate_percent"))
            for h in history
            if (h.http_metrics or {}).get("error_rate_percent") is not None
        ]
        error_rate_trend = round(err_rates[-1] - err_rates[0], 3) if len(err_rates) >= 2 else None

        rec_durations = [
            float((h.fault_telemetry or {}).get("recovery_duration_s"))
            for h in history
            if (h.fault_telemetry or {}).get("recovery_duration_s") is not None
        ]
        recovery_duration_s = round(rec_durations[-1], 3) if rec_durations else None

        fault_intensity = None
        if isinstance(fault_config, dict):
            params = fault_config.get("parameters") or {}
            for key in ("latency_ms", "loss_percent", "workers", "memory_mb", "duration"):
                if isinstance(params.get(key), (int, float)) and not isinstance(params.get(key), bool):
                    fault_intensity = float(params[key])
                    break

        features: Dict[str, Optional[float]] = {
            "recent_failure_frequency": recent_failure_frequency,
            "consecutive_successes": float(consecutive_successes) if assertion_runs else None,
            "avg_execution_duration_ms": avg_duration_ms,
            "latency_variation_ms": latency_variation_ms,
            "baseline_latency_deviation_ms": baseline_latency_deviation_ms,
            "recent_timeout_frequency": recent_timeout_frequency,
            "memory_growth_mb": memory_growth_mb,
            "cpu_utilization_variation": cpu_variation,
            "error_rate_trend": error_rate_trend,
            "recovery_duration_s": recovery_duration_s,
            "fault_intensity": fault_intensity,
            "prior_comparable_outcomes_count": float(len(assertion_runs)),
            "prior_comparable_failures_count": float(len(failures)),
        }

        missing_features = [k for k, v in features.items() if v is None]
        return {
            "schema_version": self.schema_version,
            "prediction_timestamp": prediction_timestamp.isoformat(),
            "features": features,
            "missing_features": missing_features,
            "units": FEATURE_UNITS,
            "source_run_ids": [h.run_id for h in history],
            "leakage_guard": "strictly_prior_created_at_lt_prediction_timestamp",
        }

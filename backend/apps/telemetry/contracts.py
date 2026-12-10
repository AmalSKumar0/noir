"""Versioned telemetry contracts, unit normalization, and extensible collector descriptors."""

import math
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Tuple

TELEMETRY_SCHEMA_VERSION = "1.0.0"
FEATURE_SCHEMA_VERSION = "1.0.0"

UNIT_MS = "ms"
UNIT_SECONDS = "s"
UNIT_PERCENT = "percent"
UNIT_MB = "mb"
UNIT_BYTES = "bytes"
UNIT_COUNT = "count"
UNIT_RPS = "req_per_sec"
UNIT_RATIO = "ratio"

VALID_UNITS = {
    UNIT_MS,
    UNIT_SECONDS,
    UNIT_PERCENT,
    UNIT_MB,
    UNIT_BYTES,
    UNIT_COUNT,
    UNIT_RPS,
    UNIT_RATIO,
}

STANDARD_UNIT_BY_METRIC_PREFIX = {
    "latency": UNIT_MS,
    "duration": UNIT_MS,
    "recovery_time": UNIT_SECONDS,
    "availability": UNIT_PERCENT,
    "error_rate": UNIT_PERCENT,
    "cpu": UNIT_PERCENT,
    "disk_usage": UNIT_PERCENT,
    "pool_utilization": UNIT_PERCENT,
    "memory": UNIT_MB,
    "throughput": UNIT_RPS,
}


class ObservationWindow:
    BASELINE = "baseline"
    FAULT_ACTIVATION = "fault_activation"
    DURING_FAULT = "during_fault"
    RECOVERY = "recovery"
    POST_RECOVERY = "post_recovery"
    EXECUTION = "execution"

    ALL = (
        BASELINE,
        FAULT_ACTIVATION,
        DURING_FAULT,
        RECOVERY,
        POST_RECOVERY,
        EXECUTION,
    )


class DataQualityStatus:
    MEASURED = "MEASURED"
    UNAVAILABLE = "UNAVAILABLE"
    COLLECTION_FAILED = "COLLECTION_FAILED"
    INVALID = "INVALID"
    INCOMPLETE_WINDOW = "INCOMPLETE_WINDOW"

    ALL = (
        MEASURED,
        UNAVAILABLE,
        COLLECTION_FAILED,
        INVALID,
        INCOMPLETE_WINDOW,
    )


ALLOWED_ATTRIBUTE_KEYS = frozenset({
    "http.method",
    "http.status_code",
    "http.route",
    "service.name",
    "service.version",
    "component",
    "target",
    "environment",
    "fault.type",
    "runner.id",
    "runner.os",
    "runner.arch",
    "collector.id",
    "probe.endpoint",
    "error.type",
    "error.code",
    "db.system",
    "worker.queue",
    "circuit_breaker.state",
    "fallback.activated",
})


def normalize_measurement(metric_name: str, value: Any, unit: str) -> Tuple[Optional[float], str, str, str]:
    """Validate and normalize a numeric metric to Noir's canonical unit.

    Returns (normalized_value, canonical_unit, quality_status, quality_note).
    """
    if value is None:
        return None, unit or UNIT_COUNT, DataQualityStatus.UNAVAILABLE, "Measurement was not collected."

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None, unit or UNIT_COUNT, DataQualityStatus.INVALID, "Non-numeric measurement value."

    num = float(value)
    if not math.isfinite(num):
        return None, unit or UNIT_COUNT, DataQualityStatus.INVALID, "Measurement is NaN or infinite."

    clean_unit = (unit or "").strip().lower()
    if clean_unit not in VALID_UNITS:
        return None, clean_unit or "unknown", DataQualityStatus.INVALID, f"Unsupported measurement unit '{unit}'."

    # Normalize compatible time, memory, and ratio units
    if clean_unit == UNIT_SECONDS and ("latency" in metric_name or "duration" in metric_name) and "recovery" not in metric_name:
        num = num * 1000.0
        clean_unit = UNIT_MS
    elif clean_unit == UNIT_BYTES and "memory" in metric_name:
        num = num / (1024.0 * 1024.0)
        clean_unit = UNIT_MB
    elif clean_unit == UNIT_RATIO and any(k in metric_name for k in ("availability", "error_rate", "cpu", "utilization")):
        num = num * 100.0
        clean_unit = UNIT_PERCENT

    if num < 0:
        return None, clean_unit, DataQualityStatus.INVALID, "Negative measurement value is invalid for this metric."

    if clean_unit == UNIT_PERCENT and num > 100.0 and "cpu" not in metric_name:
        return None, clean_unit, DataQualityStatus.INVALID, "Percentage metric exceeds 100%."

    return round(num, 4), clean_unit, DataQualityStatus.MEASURED, ""


@dataclass(frozen=True)
class CollectorDescriptor:
    collector_id: str
    supported_measurements: List[str]
    required_permissions: List[str]
    collection_interval_seconds: float
    units: Dict[str, str]
    source_identity: str
    availability_status: str = "AVAILABLE"
    schema_version: str = TELEMETRY_SCHEMA_VERSION
    collection_errors: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class TelemetryCollector(ABC):
    """Stable read-only collector interface for Noir telemetry sources."""

    @abstractmethod
    def describe(self) -> CollectorDescriptor:
        """Return collector capabilities, permissions, units, and availability."""

    @abstractmethod
    def collect(self, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Collect normalized observation dictionaries without arbitrary shell execution."""


class BuiltinCollectorRegistry:
    """Tracks supported and unsupported collection sources in the current deployment."""

    def descriptors(self) -> List[Dict[str, Any]]:
        items = [
            CollectorDescriptor(
                collector_id="go_cli_execution_collector",
                supported_measurements=["execution_duration_ms", "runner_memory_mb", "runner_cpu_percent"],
                required_permissions=["local_workspace_read", "proc_self_read"],
                collection_interval_seconds=0.0,
                units={"execution_duration_ms": UNIT_MS, "runner_memory_mb": UNIT_MB, "runner_cpu_percent": UNIT_PERCENT},
                source_identity="noir-cli-runner",
                availability_status="AVAILABLE",
            ),
            CollectorDescriptor(
                collector_id="pytest_junit_collector",
                supported_measurements=["assertion_outcome", "test_duration_ms", "timeout_count"],
                required_permissions=["junit_xml_read"],
                collection_interval_seconds=0.0,
                units={"test_duration_ms": UNIT_MS, "timeout_count": UNIT_COUNT},
                source_identity="pytest-junit",
                availability_status="AVAILABLE",
            ),
            CollectorDescriptor(
                collector_id="http_probe_collector",
                supported_measurements=[
                    "request_count", "successful_request_count", "failed_request_count",
                    "response_latency_ms", "p50_latency_ms", "p95_latency_ms", "p99_latency_ms",
                    "throughput_rps", "timeout_count", "error_rate_percent",
                ],
                required_permissions=["http_health_probe_get"],
                collection_interval_seconds=1.0,
                units={"response_latency_ms": UNIT_MS, "throughput_rps": UNIT_RPS, "error_rate_percent": UNIT_PERCENT},
                source_identity="steady-state-http-probe",
                availability_status="AVAILABLE",
            ),
            CollectorDescriptor(
                collector_id="otel_compatible_collector",
                supported_measurements=["http_request_duration_ms", "trace_span_duration_ms", "structured_log_event"],
                required_permissions=["authenticated_telemetry_ingest_api"],
                collection_interval_seconds=0.0,
                units={"http_request_duration_ms": UNIT_MS, "trace_span_duration_ms": UNIT_MS},
                source_identity="otlp-json-ingest",
                availability_status="AVAILABLE",
            ),
            CollectorDescriptor(
                collector_id="target_database_pool_collector",
                supported_measurements=["db_active_connections", "db_pool_utilization_percent", "db_query_duration_ms"],
                required_permissions=["target_db_instrumentation_endpoint"],
                collection_interval_seconds=5.0,
                units={"db_pool_utilization_percent": UNIT_PERCENT, "db_query_duration_ms": UNIT_MS},
                source_identity="target-db-metrics",
                availability_status="REQUIRES_APP_INSTRUMENTATION",
                collection_errors=["Requires target application to emit DB pool metrics via telemetry ingest or OTel."],
            ),
            CollectorDescriptor(
                collector_id="target_worker_queue_collector",
                supported_measurements=["worker_queue_depth", "worker_task_duration_ms", "worker_failed_tasks"],
                required_permissions=["target_worker_instrumentation_endpoint"],
                collection_interval_seconds=5.0,
                units={"worker_queue_depth": UNIT_COUNT, "worker_task_duration_ms": UNIT_MS},
                source_identity="target-worker-metrics",
                availability_status="REQUIRES_APP_INSTRUMENTATION",
                collection_errors=["Requires target worker instrumentation to emit queue metrics."],
            ),
        ]
        return [d.to_dict() for d in items]


collector_registry = BuiltinCollectorRegistry()

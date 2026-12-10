"""Modular telemetry ingestion, observation-window aggregation, baseline comparison, and quality checks."""

import logging
from datetime import datetime, timedelta, timezone as dt_timezone
from typing import Any, Dict, List, Optional, Sequence

from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.intelligence.redaction import redact_sensitive
from apps.projects.chaos_reporting import MetricsAggregator

from .contracts import (
    ALLOWED_ATTRIBUTE_KEYS,
    TELEMETRY_SCHEMA_VERSION,
    DataQualityStatus,
    ObservationWindow,
    normalize_measurement,
)
from .models import (
    BaselineComparison,
    ExecutionTelemetrySummary,
    ObservationWindowRecord,
    StructuredLogEvent,
    TelemetryBaseline,
    TelemetryObservation,
)
from .otel import normalize_otel_payload

logger = logging.getLogger("apps.telemetry")

MAX_INGEST_BATCH_SIZE = 500
ALL_METRIC_DOMAINS = ("http_probe", "target_system", "runner_system", "database", "dependency", "worker")


def parse_event_timestamp(raw_ts: Any, now: datetime) -> tuple:
    """Parse an ISO timestamp or epoch seconds; detect clock skew."""
    note = ""
    if raw_ts is None or raw_ts == "":
        return now, "Missing event_timestamp; defaulted to server ingestion time."
    parsed = None
    if isinstance(raw_ts, (int, float)):
        try:
            parsed = datetime.fromtimestamp(float(raw_ts), tz=dt_timezone.utc)
        except (ValueError, OSError):
            parsed = None
    elif isinstance(raw_ts, str):
        parsed = parse_datetime(raw_ts.strip())
        if parsed is not None and timezone.is_naive(parsed):
            parsed = timezone.make_aware(parsed, dt_timezone.utc)
    if parsed is None:
        return now, "Unparseable event_timestamp; defaulted to server ingestion time."
    if parsed > now + timedelta(seconds=60):
        note = "Clock skew detected: event_timestamp is in the future relative to server ingestion time."
    return parsed, note


def sanitize_attributes(raw_attrs: Any) -> Dict[str, Any]:
    if not isinstance(raw_attrs, dict):
        return {}
    clean: Dict[str, Any] = {}
    for key, val in raw_attrs.items():
        k = str(key or "").strip()
        if k not in ALLOWED_ATTRIBUTE_KEYS or val is None:
            continue
        if isinstance(val, (bool, int, float)):
            clean[k] = val
        else:
            clean[k] = redact_sensitive(str(val), 250)
    return clean


class TelemetryIngestionPipeline:
    """Validates, normalizes, redacts, and persists telemetry observations, windows, and logs."""

    def ingest_batch(
        self,
        project,
        payload: Dict[str, Any],
        run=None,
        campaign=None,
        attempt=None,
        fault_injection=None,
    ) -> Dict[str, Any]:
        now = timezone.now()
        raw_obs = list(payload.get("observations") or [])
        raw_logs = list(payload.get("logs") or [])
        raw_windows = list(payload.get("windows") or [])
        otel_payload = payload.get("otel")

        if otel_payload:
            otel_obs, otel_logs = normalize_otel_payload(otel_payload)
            raw_obs.extend(otel_obs)
            raw_logs.extend(otel_logs)

        if len(raw_obs) > MAX_INGEST_BATCH_SIZE or len(raw_logs) > MAX_INGEST_BATCH_SIZE:
            raise ValueError(f"Batch exceeds maximum allowed size ({MAX_INGEST_BATCH_SIZE} items).")

        persisted_obs = 0
        duplicate_obs = 0
        invalid_obs = 0
        unavailable_obs = 0

        for item in raw_obs:
            if not isinstance(item, dict):
                invalid_obs += 1
                continue
            metric_name = str(item.get("metric_name") or "").strip()[:120]
            if not metric_name:
                invalid_obs += 1
                continue
            unit = str(item.get("unit") or "count").strip()
            event_ts, skew_note = parse_event_timestamp(item.get("event_timestamp"), now)
            window = str(item.get("window") or ObservationWindow.EXECUTION).strip()
            if window not in ObservationWindow.ALL:
                window = ObservationWindow.EXECUTION

            explicit_quality = str(item.get("quality_status") or "").strip()
            raw_val = item.get("value")
            structured_val = item.get("structured_value")

            if explicit_quality in (DataQualityStatus.COLLECTION_FAILED, DataQualityStatus.UNAVAILABLE):
                norm_val = None
                canon_unit = unit.lower()
                q_status = explicit_quality
                base_note = redact_sensitive(item.get("quality_notes") or "Source unavailable or collection failed.", 400)
                q_note = "; ".join(part for part in (base_note, skew_note) if part)[:500]
            elif structured_val is not None and raw_val is None:
                norm_val = None
                canon_unit = unit.lower()
                q_status = DataQualityStatus.MEASURED
                q_note = skew_note
            else:
                norm_val, canon_unit, q_status, norm_note = normalize_measurement(metric_name, raw_val, unit)
                q_note = "; ".join(part for part in (norm_note, skew_note) if part)[:500]

            if q_status == DataQualityStatus.INVALID:
                invalid_obs += 1
            elif q_status in (DataQualityStatus.UNAVAILABLE, DataQualityStatus.COLLECTION_FAILED):
                unavailable_obs += 1

            idem_key = str(item.get("idempotency_key") or "").strip()[:128]
            if idem_key and TelemetryObservation.objects.filter(project=project, idempotency_key=idem_key).exists():
                duplicate_obs += 1
                continue

            try:
                with transaction.atomic():
                    TelemetryObservation.objects.create(
                        idempotency_key=idem_key,
                        project=project,
                        campaign=campaign,
                        attempt=attempt,
                        run=run,
                        fault_injection=fault_injection,
                        metric_name=metric_name,
                        numeric_value=norm_val,
                        structured_value=structured_val if isinstance(structured_val, (dict, list)) else None,
                        unit=canon_unit[:32],
                        event_timestamp=event_ts,
                        source=str(item.get("source") or "noir_cli")[:80],
                        target_component=str(item.get("target_component") or "")[:120],
                        window=window,
                        collection_method=str(item.get("collection_method") or "direct_ingest")[:80],
                        attributes=sanitize_attributes(item.get("attributes")),
                        quality_status=q_status,
                        quality_notes=q_note,
                        schema_version=str(item.get("schema_version") or TELEMETRY_SCHEMA_VERSION)[:32],
                    )
                persisted_obs += 1
            except IntegrityError:
                duplicate_obs += 1

        persisted_logs = 0
        log_objects: List[StructuredLogEvent] = []
        for l_item in raw_logs:
            if not isinstance(l_item, dict):
                continue
            msg = redact_sensitive(l_item.get("message") or "", 2000)
            if not msg:
                continue
            ts, _ = parse_event_timestamp(l_item.get("timestamp"), now)
            log_objects.append(
                StructuredLogEvent(
                    project=project,
                    run=run,
                    campaign=campaign,
                    fault_injection=fault_injection,
                    timestamp=ts,
                    severity=str(l_item.get("severity") or "INFO")[:20].upper(),
                    component=str(l_item.get("component") or "")[:120],
                    event_type=str(l_item.get("event_type") or "log")[:80],
                    error_code=redact_sensitive(l_item.get("error_code") or "", 64),
                    exception_type=redact_sensitive(l_item.get("exception_type") or "", 120),
                    message=msg,
                    trace_id=str(l_item.get("trace_id") or "")[:64],
                    span_id=str(l_item.get("span_id") or "")[:32],
                    attributes=sanitize_attributes(l_item.get("attributes")),
                    schema_version=TELEMETRY_SCHEMA_VERSION,
                )
            )
        if log_objects:
            StructuredLogEvent.objects.bulk_create(log_objects)
            persisted_logs = len(log_objects)

        windows_updated = 0
        for w_item in raw_windows[:20]:
            if not isinstance(w_item, dict):
                continue
            w_name = str(w_item.get("window_name") or "").strip()
            if w_name not in ObservationWindow.ALL:
                continue
            w_start, _ = parse_event_timestamp(w_item.get("started_at"), now) if w_item.get("started_at") else (None, "")
            w_end, _ = parse_event_timestamp(w_item.get("ended_at"), now) if w_item.get("ended_at") else (None, "")
            latencies = [
                float(x)
                for x in (w_item.get("latencies_ms") or [])
                if isinstance(x, (int, float)) and not isinstance(x, bool) and x >= 0
            ]
            dist = MetricsAggregator.calculate_percentiles(latencies)
            sample_count = int(w_item.get("sample_count") or len(latencies))
            completeness = "complete" if (w_start and w_end and sample_count > 0) else ("partial" if sample_count > 0 else "unavailable")
            ObservationWindowRecord.objects.create(
                project=project,
                campaign=campaign,
                attempt=attempt,
                run=run,
                fault_injection=fault_injection,
                window_name=w_name,
                started_at=w_start,
                ended_at=w_end,
                sample_count=sample_count,
                completeness=completeness,
                metrics_summary={
                    "latency_distribution": dist,
                    "error_rate_percent": w_item.get("error_rate_percent"),
                    "throughput_rps": w_item.get("throughput_rps"),
                    "timeout_count": w_item.get("timeout_count"),
                },
                data_quality={
                    "completeness": completeness,
                    "missing_bounds": not bool(w_start and w_end),
                },
            )
            windows_updated += 1

        if run is not None:
            self.rebuild_summary_for_run(
                project=project,
                run=run,
                campaign=campaign,
                attempt=attempt,
                fault_injection=fault_injection,
                extra_payload=payload,
            )

        return {
            "persisted_observations": persisted_obs,
            "duplicate_observations": duplicate_obs,
            "invalid_observations": invalid_obs,
            "unavailable_observations": unavailable_obs,
            "persisted_logs": persisted_logs,
            "windows_recorded": windows_updated,
        }

    def rebuild_summary_for_run(
        self,
        project,
        run,
        campaign=None,
        attempt=None,
        fault_injection=None,
        extra_payload: Optional[Dict[str, Any]] = None,
    ) -> ExecutionTelemetrySummary:
        extra = extra_payload or {}
        obs_qs = TelemetryObservation.objects.filter(project=project, run=run)

        def _latest(name: str, source_filter: Optional[str] = None):
            qs = obs_qs.filter(metric_name=name, quality_status=DataQualityStatus.MEASURED)
            if source_filter:
                qs = qs.filter(source=source_filter)
            row = qs.order_by("-event_timestamp", "-id").first()
            return row.numeric_value if row else None

        lat_values = list(
            obs_qs.filter(
                metric_name__in=["response_latency_ms", "http_request_duration_ms", "trace_span_duration_ms"],
                quality_status=DataQualityStatus.MEASURED,
                numeric_value__isnull=False,
            ).values_list("numeric_value", flat=True)
        )
        lat_dist = MetricsAggregator.calculate_percentiles(lat_values)

        http_metrics = {
            "request_count": _latest("request_count"),
            "successful_request_count": _latest("successful_request_count"),
            "failed_request_count": _latest("failed_request_count"),
            "response_latency_ms": lat_dist,
            "throughput_rps": _latest("throughput_rps"),
            "timeout_count": _latest("timeout_count"),
            "error_rate_percent": _latest("error_rate_percent"),
        }
        system_metrics = {
            "runner": {
                "cpu_percent": _latest("runner_cpu_percent"),
                "memory_mb": _latest("runner_memory_mb"),
                "available_memory_mb": _latest("runner_available_memory_mb"),
            },
            "target": {
                "cpu_percent": _latest("target_cpu_percent"),
                "memory_mb": _latest("target_memory_mb"),
                "available_memory_mb": _latest("target_available_memory_mb"),
                "disk_usage_percent": _latest("target_disk_usage_percent"),
                "process_available": _latest("target_process_available"),
            },
        }
        db_metrics = {
            "active_connections": _latest("db_active_connections"),
            "pool_utilization_percent": _latest("db_pool_utilization_percent"),
            "query_duration_ms": _latest("db_query_duration_ms"),
            "failed_queries": _latest("db_failed_queries"),
            "connection_timeouts": _latest("db_connection_timeouts"),
        }
        dependency_metrics = {
            "availability_percent": _latest("dependency_availability_percent"),
            "response_latency_ms": _latest("dependency_response_latency_ms"),
            "connection_errors": _latest("dependency_connection_errors"),
            "timeout_frequency": _latest("dependency_timeout_frequency"),
            "retry_attempts": _latest("dependency_retry_attempts"),
            "fallback_activated": _latest("fallback_activated"),
        }
        worker_metrics = {
            "queue_depth": _latest("worker_queue_depth"),
            "task_duration_ms": _latest("worker_task_duration_ms"),
            "failed_tasks": _latest("worker_failed_tasks"),
            "retry_count": _latest("worker_retry_count"),
        }

        unavailable_sources: List[str] = []
        if not lat_values and http_metrics["request_count"] is None:
            unavailable_sources.append("http_metrics")
        if system_metrics["target"]["cpu_percent"] is None and system_metrics["target"]["memory_mb"] is None:
            unavailable_sources.append("target_system_metrics")
        if db_metrics["active_connections"] is None and db_metrics["query_duration_ms"] is None:
            unavailable_sources.append("database_metrics")
        if dependency_metrics["availability_percent"] is None and dependency_metrics["response_latency_ms"] is None:
            unavailable_sources.append("dependency_metrics")
        if worker_metrics["queue_depth"] is None and worker_metrics["task_duration_ms"] is None:
            unavailable_sources.append("worker_metrics")

        fault_telemetry = dict(extra.get("fault_telemetry") or {})
        if fault_injection and not fault_telemetry:
            fault_telemetry = {
                "fault_type": fault_injection.fault_type,
                "target": fault_injection.target,
                "requested_parameters": dict(fault_injection.parameters or {}),
                "verified_effective_intensity": _latest("verified_fault_intensity"),
                "activation_confirmed": bool(_latest("fault_activation_confirmed")),
                "recovery_duration_s": _latest("recovery_time_seconds"),
            }
        elif attempt and attempt.fault_config and not fault_telemetry:
            fault_telemetry = {
                "fault_type": attempt.fault_config.get("fault_type"),
                "target": attempt.fault_config.get("target"),
                "requested_parameters": dict(attempt.fault_config.get("parameters") or {}),
                "verified_effective_intensity": _latest("verified_fault_intensity"),
                "activation_confirmed": bool(_latest("fault_activation_confirmed")),
                "recovery_duration_s": _latest("recovery_time_seconds"),
            }

        quality_counts = {
            status_key: obs_qs.filter(quality_status=status_key).count()
            for status_key in DataQualityStatus.ALL
        }

        failure_class = str(extra.get("failure_classification") or "")
        if not failure_class:
            if run.status == "error":
                failure_class = "infrastructure_or_fixture_error"
            elif run.status == "failed":
                failure_class = "assertion_failure"

        summary, _ = ExecutionTelemetrySummary.objects.update_or_create(
            run=run,
            defaults={
                "project": project,
                "campaign": campaign,
                "attempt": attempt,
                "fault_injection": fault_injection,
                "test_id": run.suite_name[:255],
                "test_revision": attempt.test_revision if attempt else 1,
                "attempt_number": run.attempt,
                "runner_id": (attempt.runner_identifier if attempt else str(extra.get("runner_id") or ""))[:128],
                "commit_sha": (run.commit or "")[:64],
                "environment": (run.environment or "")[:120],
                "started_at": attempt.started_at if attempt else run.created_at,
                "ended_at": attempt.completed_at if attempt else timezone.now(),
                "duration_ms": run.duration_ms,
                "assertion_outcome": run.status,
                "expected_behavior": redact_sensitive(extra.get("expected_behavior") or "", 1000),
                "observed_behavior": redact_sensitive(run.logs or "", 2000),
                "failure_classification": failure_class,
                "runner_error": redact_sensitive(attempt.runner_error if attempt else (extra.get("runner_error") or ""), 1000),
                "fixture_error": redact_sensitive(extra.get("fixture_error") or (run.logs if run.status == "error" else ""), 1000),
                "timeout_occurred": bool(extra.get("timeout_occurred") or (http_metrics["timeout_count"] or 0) > 0),
                "retry_count": attempt.infra_retry_number if attempt else max(0, run.attempt - 1),
                "cancellation_status": "cancelled" if (attempt and attempt.status == "CANCELLED") else "none",
                "cleanup_status": attempt.cleanup_status if attempt else "not_needed",
                "http_metrics": http_metrics,
                "system_metrics": system_metrics,
                "db_metrics": db_metrics,
                "dependency_metrics": dependency_metrics,
                "worker_metrics": worker_metrics,
                "fault_telemetry": fault_telemetry,
                "unavailable_sources": unavailable_sources,
                "quality_summary": {
                    "observation_counts": quality_counts,
                    "total_observations": sum(quality_counts.values()),
                    "unavailable_sources_count": len(unavailable_sources),
                },
                "schema_version": TELEMETRY_SCHEMA_VERSION,
            },
        )
        return summary


def create_baseline_from_summaries(
    project,
    name: str,
    environment: str,
    summaries: Sequence[ExecutionTelemetrySummary],
    target_component: str = "",
    workload_label: str = "",
) -> TelemetryBaseline:
    """Create a versioned contextual baseline from historical ExecutionTelemetrySummary rows."""
    latencies = []
    error_rates = []
    throughputs = []
    memories = []
    durations = []
    run_ids = []

    for s in summaries:
        run_ids.append(s.run_id)
        if s.duration_ms is not None:
            durations.append(float(s.duration_ms))
        http_lat = ((s.http_metrics or {}).get("response_latency_ms") or {}).get("mean")
        if http_lat is not None:
            latencies.append(float(http_lat))
        err_rate = (s.http_metrics or {}).get("error_rate_percent")
        if err_rate is not None:
            error_rates.append(float(err_rate))
        tp = (s.http_metrics or {}).get("throughput_rps")
        if tp is not None:
            throughputs.append(float(tp))
        mem = ((s.system_metrics or {}).get("target") or {}).get("memory_mb")
        if mem is not None:
            memories.append(float(mem))

    def _avg(vals):
        return round(sum(vals) / len(vals), 3) if vals else None

    latest_ver = (
        TelemetryBaseline.objects.filter(project=project, name=name).order_by("-version").values_list("version", flat=True).first()
        or 0
    )
    return TelemetryBaseline.objects.create(
        project=project,
        version=latest_ver + 1,
        name=name,
        environment=environment,
        target_component=target_component,
        workload_label=workload_label,
        sample_count=len(summaries),
        stats={
            "avg_duration_ms": _avg(durations),
            "mean_latency_ms": _avg(latencies),
            "error_rate_percent": _avg(error_rates),
            "throughput_rps": _avg(throughputs),
            "target_memory_mb": _avg(memories),
        },
        source_run_ids=run_ids,
        data_quality={
            "sample_count": len(summaries),
            "has_http_latency": len(latencies) > 0,
            "has_target_memory": len(memories) > 0,
        },
    )


def compare_summary_to_baseline(summary: ExecutionTelemetrySummary, baseline: TelemetryBaseline) -> BaselineComparison:
    """Deterministic pre/post comparison against a contextual baseline (never divides by zero)."""
    incompat: List[str] = []
    if (summary.environment or "").strip().lower() != (baseline.environment or "").strip().lower():
        incompat.append(f"Environment mismatch: summary='{summary.environment}' vs baseline='{baseline.environment}'.")
    if baseline.commit_sha and summary.commit_sha and baseline.commit_sha != summary.commit_sha:
        incompat.append("Commit SHA differs between summary and baseline.")

    b_stats = baseline.stats or {}
    cur_lat = ((summary.http_metrics or {}).get("response_latency_ms") or {}).get("mean")
    if cur_lat is None and summary.duration_ms is not None and b_stats.get("mean_latency_ms") is None:
        cur_lat_cmp = summary.duration_ms
        base_lat_cmp = b_stats.get("avg_duration_ms")
    else:
        cur_lat_cmp = cur_lat
        base_lat_cmp = b_stats.get("mean_latency_ms")

    abs_lat_delta = round(cur_lat_cmp - base_lat_cmp, 3) if (cur_lat_cmp is not None and base_lat_cmp is not None) else None
    pct_lat = MetricsAggregator.calculate_percentage_change(base_lat_cmp, cur_lat_cmp, higher_is_better=False)

    cur_err = (summary.http_metrics or {}).get("error_rate_percent")
    base_err = b_stats.get("error_rate_percent")
    err_delta = round(cur_err - base_err, 3) if (cur_err is not None and base_err is not None) else None

    cur_tp = (summary.http_metrics or {}).get("throughput_rps")
    base_tp = b_stats.get("throughput_rps")
    tp_pct = MetricsAggregator.calculate_percentage_change(base_tp, cur_tp, higher_is_better=True)

    cur_mem = ((summary.system_metrics or {}).get("target") or {}).get("memory_mb")
    base_mem = b_stats.get("target_memory_mb")
    mem_growth = round(cur_mem - base_mem, 3) if (cur_mem is not None and base_mem is not None) else None

    deltas = {
        "absolute_latency_change_ms": abs_lat_delta,
        "percentage_latency_change": pct_lat,
        "error_rate_change_percent": err_delta,
        "throughput_change": tp_pct,
        "memory_growth_mb": mem_growth,
        "recovery_duration_s": (summary.fault_telemetry or {}).get("recovery_duration_s"),
    }

    return BaselineComparison.objects.create(
        project=summary.project,
        summary=summary,
        baseline=baseline,
        compatible_context=len(incompat) == 0,
        incompatibility_reasons=incompat,
        deltas=deltas,
    )

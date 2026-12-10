"""Lightweight OpenTelemetry-compatible normalization for metrics, spans, and logs."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

from apps.intelligence.redaction import redact_sensitive

from .contracts import ALLOWED_ATTRIBUTE_KEYS, UNIT_COUNT, UNIT_MS, ObservationWindow


def _otel_attrs_to_dict(raw_attrs: Any) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    if isinstance(raw_attrs, dict):
        items = raw_attrs.items()
    elif isinstance(raw_attrs, list):
        items = [
            (a.get("key"), (a.get("value") or {}).get("stringValue") or (a.get("value") or {}).get("intValue") or (a.get("value") or {}).get("doubleValue") or (a.get("value") or {}).get("boolValue"))
            for a in raw_attrs
            if isinstance(a, dict)
        ]
    else:
        return out

    for key, val in items:
        k = str(key or "").strip()
        if k in ALLOWED_ATTRIBUTE_KEYS and val is not None:
            out[k] = redact_sensitive(val, 250) if isinstance(val, str) else val
    return out


def _ns_to_iso(ns_val: Any) -> str:
    try:
        sec = float(ns_val) / 1e9
        return datetime.fromtimestamp(sec, tz=timezone.utc).isoformat()
    except (TypeError, ValueError, OSError):
        return datetime.now(timezone.utc).isoformat()


def normalize_otel_payload(otel_payload: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Convert OTLP-style JSON spans/metrics/logs into Noir observations and structured logs."""
    observations: List[Dict[str, Any]] = []
    logs: List[Dict[str, Any]] = []

    if not isinstance(otel_payload, dict):
        return observations, logs

    # 1. ResourceSpans -> duration observations & trace correlation
    for rspan in (otel_payload.get("resourceSpans") or [])[:50]:
        res_attrs = _otel_attrs_to_dict((rspan.get("resource") or {}).get("attributes"))
        service_name = str(res_attrs.get("service.name") or "otel-service")[:120]
        for sspan in (rspan.get("scopeSpans") or [])[:50]:
            for span in (sspan.get("spans") or [])[:200]:
                start_ns = span.get("startTimeUnixNano")
                end_ns = span.get("endTimeUnixNano")
                duration_ms = None
                if start_ns is not None and end_ns is not None:
                    try:
                        duration_ms = max(0.0, (float(end_ns) - float(start_ns)) / 1e6)
                    except (TypeError, ValueError):
                        duration_ms = None
                span_attrs = {**res_attrs, **_otel_attrs_to_dict(span.get("attributes"))}
                observations.append({
                    "metric_name": "trace_span_duration_ms",
                    "value": duration_ms,
                    "unit": UNIT_MS,
                    "event_timestamp": _ns_to_iso(end_ns or start_ns),
                    "source": "otel_ingest",
                    "target_component": service_name,
                    "window": ObservationWindow.EXECUTION,
                    "collection_method": "otel_compatible_collector",
                    "attributes": {
                        **span_attrs,
                        "trace_id": str(span.get("traceId") or "")[:64],
                        "span_id": str(span.get("spanId") or "")[:32],
                    },
                })
                status_obj = span.get("status") or {}
                if status_obj.get("code") in (2, "STATUS_CODE_ERROR", "ERROR"):
                    logs.append({
                        "timestamp": _ns_to_iso(end_ns or start_ns),
                        "severity": "ERROR",
                        "component": service_name,
                        "event_type": "otel_span_error",
                        "message": redact_sensitive(status_obj.get("message") or span.get("name") or "OTel span error", 1000),
                        "trace_id": str(span.get("traceId") or "")[:64],
                        "span_id": str(span.get("spanId") or "")[:32],
                        "attributes": span_attrs,
                    })

    # 2. ResourceMetrics -> metric observations
    for rmetric in (otel_payload.get("resourceMetrics") or [])[:50]:
        res_attrs = _otel_attrs_to_dict((rmetric.get("resource") or {}).get("attributes"))
        service_name = str(res_attrs.get("service.name") or "otel-service")[:120]
        for smetric in (rmetric.get("scopeMetrics") or [])[:50]:
            for metric in (smetric.get("metrics") or [])[:100]:
                name = str(metric.get("name") or "otel_metric")[:120]
                unit = str(metric.get("unit") or UNIT_COUNT).lower()
                points = (
                    (metric.get("gauge") or {}).get("dataPoints")
                    or (metric.get("sum") or {}).get("dataPoints")
                    or []
                )
                for dp in points[:100]:
                    val = dp.get("asDouble") if dp.get("asDouble") is not None else dp.get("asInt")
                    dp_attrs = {**res_attrs, **_otel_attrs_to_dict(dp.get("attributes"))}
                    observations.append({
                        "metric_name": name,
                        "value": val,
                        "unit": unit if unit in ("ms", "s", "percent", "mb", "bytes", "count", "req_per_sec", "ratio") else UNIT_COUNT,
                        "event_timestamp": _ns_to_iso(dp.get("timeUnixNano")),
                        "source": "otel_ingest",
                        "target_component": service_name,
                        "window": ObservationWindow.EXECUTION,
                        "collection_method": "otel_compatible_collector",
                        "attributes": dp_attrs,
                    })

    # 3. ResourceLogs -> structured log events
    for rlog in (otel_payload.get("resourceLogs") or [])[:50]:
        res_attrs = _otel_attrs_to_dict((rlog.get("resource") or {}).get("attributes"))
        service_name = str(res_attrs.get("service.name") or "otel-service")[:120]
        for slog in (rlog.get("scopeLogs") or [])[:50]:
            for rec in (slog.get("logRecords") or [])[:200]:
                body = rec.get("body") or {}
                msg = body.get("stringValue") if isinstance(body, dict) else str(body)
                logs.append({
                    "timestamp": _ns_to_iso(rec.get("timeUnixNano")),
                    "severity": str(rec.get("severityText") or "INFO")[:20].upper(),
                    "component": service_name,
                    "event_type": "otel_log",
                    "message": redact_sensitive(msg or "", 1500),
                    "trace_id": str(rec.get("traceId") or "")[:64],
                    "span_id": str(rec.get("spanId") or "")[:32],
                    "attributes": {**res_attrs, **_otel_attrs_to_dict(rec.get("attributes"))},
                })

    return observations, logs

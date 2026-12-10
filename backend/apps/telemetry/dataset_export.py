"""Authorized, reproducible telemetry dataset export in JSONL and CSV formats."""

import csv
import hashlib
import io
import json
from typing import Any, Dict, List, Optional

from django.utils import timezone

from .contracts import FEATURE_SCHEMA_VERSION, TELEMETRY_SCHEMA_VERSION
from .features import TemporalFeatureExtractor
from .models import ExecutionTelemetrySummary, TelemetryDatasetExport


def _map_outcome_label(summary: ExecutionTelemetrySummary) -> str:
    """Explicitly separate assertion outcomes from infrastructure errors and cancellations."""
    if summary.cancellation_status == "cancelled" or summary.assertion_outcome == "cancelled":
        return "cancelled"
    if summary.assertion_outcome == "error":
        return "infrastructure_error"
    if summary.assertion_outcome == "skipped":
        return "incomplete"
    if summary.assertion_outcome in ("passed", "failed"):
        return summary.assertion_outcome
    return "incomplete"


def export_project_dataset(
    project,
    user,
    export_format: str = "jsonl",
    start_ts=None,
    end_ts=None,
    environment: Optional[str] = None,
    exclude_infrastructure_errors: bool = False,
) -> Dict[str, Any]:
    fmt = export_format.lower().strip()
    if fmt not in ("jsonl", "csv"):
        raise ValueError("export_format must be 'jsonl' or 'csv'.")

    qs = ExecutionTelemetrySummary.objects.filter(project=project).select_related("run", "campaign", "attempt")
    if start_ts is not None:
        qs = qs.filter(created_at__gte=start_ts)
    if end_ts is not None:
        qs = qs.filter(created_at__lte=end_ts)
    if environment:
        qs = qs.filter(environment=environment)
    if exclude_infrastructure_errors:
        qs = qs.exclude(assertion_outcome="error")

    summaries = list(qs.order_by("created_at", "id")[:5000])
    extractor = TemporalFeatureExtractor()

    records: List[Dict[str, Any]] = []
    source_run_ids: List[int] = []
    for summary in summaries:
        source_run_ids.append(summary.run_id)
        pred_ts = summary.created_at
        fault_cfg = summary.fault_telemetry or {}
        extracted = extractor.extract(
            project=project,
            prediction_timestamp=pred_ts,
            test_id=summary.test_id,
            environment=summary.environment,
            fault_config=fault_cfg,
        )
        records.append({
            "schema_version": TELEMETRY_SCHEMA_VERSION,
            "feature_schema_version": FEATURE_SCHEMA_VERSION,
            "project_id": project.pk,
            "run_id": summary.run_id,
            "campaign_id": summary.campaign_id,
            "test_id": summary.test_id,
            "test_revision": summary.test_revision,
            "attempt_number": summary.attempt_number,
            "commit_sha": summary.commit_sha,
            "environment": summary.environment,
            "created_at": summary.created_at.isoformat(),
            "duration_ms": summary.duration_ms,
            "observed_outcome": _map_outcome_label(summary),
            "raw_assertion_outcome": summary.assertion_outcome,
            "fault_configuration": fault_cfg,
            "http_metrics": summary.http_metrics,
            "system_metrics": summary.system_metrics,
            "data_quality": summary.quality_summary,
            "unavailable_sources": summary.unavailable_sources,
            "features": extracted["features"],
            "missing_features": extracted["missing_features"],
        })

    if fmt == "jsonl":
        content = "\n".join(json.dumps(rec, sort_keys=True) for rec in records)
        if content:
            content += "\n"
    else:
        buf = io.StringIO()
        fieldnames = [
            "project_id",
            "run_id",
            "campaign_id",
            "test_id",
            "test_revision",
            "attempt_number",
            "commit_sha",
            "environment",
            "created_at",
            "duration_ms",
            "observed_outcome",
            "raw_assertion_outcome",
            "unavailable_sources",
            "features_json",
            "missing_features_json",
            "data_quality_json",
        ]
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        for rec in records:
            writer.writerow({
                "project_id": rec["project_id"],
                "run_id": rec["run_id"],
                "campaign_id": rec["campaign_id"] or "",
                "test_id": rec["test_id"],
                "test_revision": rec["test_revision"],
                "attempt_number": rec["attempt_number"],
                "commit_sha": rec["commit_sha"],
                "environment": rec["environment"],
                "created_at": rec["created_at"],
                "duration_ms": rec["duration_ms"] if rec["duration_ms"] is not None else "",
                "observed_outcome": rec["observed_outcome"],
                "raw_assertion_outcome": rec["raw_assertion_outcome"],
                "unavailable_sources": ",".join(rec["unavailable_sources"]),
                "features_json": json.dumps(rec["features"], sort_keys=True),
                "missing_features_json": json.dumps(rec["missing_features"]),
                "data_quality_json": json.dumps(rec["data_quality"], sort_keys=True),
            })
        content = buf.getvalue()

    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
    inclusion = {"environment": environment or "all"}
    exclusion = {"exclude_infrastructure_errors": exclude_infrastructure_errors}

    manifest = TelemetryDatasetExport.objects.create(
        project=project,
        created_by=user,
        export_format=fmt,
        schema_version=TELEMETRY_SCHEMA_VERSION,
        feature_schema_version=FEATURE_SCHEMA_VERSION,
        time_range_start=start_ts,
        time_range_end=end_ts,
        inclusion_criteria=inclusion,
        exclusion_criteria=exclusion,
        source_run_ids=source_run_ids,
        record_count=len(records),
        digest_sha256=digest,
    )

    return {
        "manifest": {
            "dataset_uid": str(manifest.dataset_uid),
            "project_id": project.pk,
            "generated_at": manifest.created_at.isoformat() if manifest.created_at else timezone.now().isoformat(),
            "export_format": fmt,
            "schema_version": TELEMETRY_SCHEMA_VERSION,
            "feature_schema_version": FEATURE_SCHEMA_VERSION,
            "inclusion_criteria": inclusion,
            "exclusion_criteria": exclusion,
            "source_run_ids": source_run_ids,
            "record_count": len(records),
            "digest_sha256": digest,
        },
        "content": content,
    }

"""Leakage prevention, group-aware partitioning, dataset versioning, and quality reports."""

import csv
import hashlib
import io
import json
from collections import Counter
from typing import Any, Dict, List, Optional, Sequence

from django.db.models import Max

from apps.telemetry.contracts import FEATURE_SCHEMA_VERSION

from .models import LABEL_SCHEMA_VERSION, LabDatasetVersion, LabExperimentRun

FORBIDDEN_LEAKY_FEATURE_KEYS = frozenset({
    "variant",
    "is_defective_variant",
    "known_defect_category",
    "ground_truth_metadata",
    "next_attempt_failure_label",
    "failure_class",
    "anomaly_label",
    "recovery_label",
    "test_id",
})


def validate_records_no_leakage(records: Sequence[Dict[str, Any]], partitions: Dict[str, List[int]]) -> List[str]:
    """Verify absence of future-data leakage, defect-label leakage, and cross-partition group overlap."""
    violations: List[str] = []
    seen_run_ids = set()
    group_to_partitions: Dict[str, set] = {}

    by_id = {r["lab_run_id"]: r for r in records}
    for part_name, ids in partitions.items():
        for rid in ids:
            if rid in seen_run_ids:
                violations.append(f"Duplicate observation lab_run_id={rid} across partitions.")
            seen_run_ids.add(rid)
            rec = by_id.get(rid)
            if not rec:
                violations.append(f"Missing record for lab_run_id={rid}.")
                continue
            grp = rec["sequence_group_id"]
            group_to_partitions.setdefault(grp, set()).add(part_name)
            feat_keys = set((rec.get("features") or {}).keys())
            leaky = feat_keys & FORBIDDEN_LEAKY_FEATURE_KEYS
            if leaky:
                violations.append(f"Leaky metadata keys present in features for lab_run_id={rid}: {sorted(leaky)}")

    for grp, parts in group_to_partitions.items():
        if len(parts) > 1:
            violations.append(f"Sequence group '{grp}' split across multiple partitions: {sorted(parts)}")

    return violations


class LabDatasetBuilder:
    """Builds immutable, group-partitioned, leakage-validated datasets from LabExperimentRun records."""

    def build_dataset(
        self,
        project,
        user,
        name: str,
        environment: str = "lab-local",
        seed: int = 42,
        unseen_variant: Optional[str] = None,
    ) -> LabDatasetVersion:
        runs = list(
            LabExperimentRun.objects.filter(project=project, environment=environment)
            .select_related("test_run")
            .order_by("created_at", "id")
        )
        if not runs:
            raise ValueError("No Noir Lab experiment runs found for this project and environment.")

        # Chronological, group-aware partitioning by sequence_group_id
        groups_ordered: List[str] = []
        group_runs: Dict[str, List[LabExperimentRun]] = {}
        for r in runs:
            if r.sequence_group_id not in group_runs:
                groups_ordered.append(r.sequence_group_id)
                group_runs[r.sequence_group_id] = []
            group_runs[r.sequence_group_id].append(r)

        partitions: Dict[str, List[int]] = {
            "train": [],
            "validation": [],
            "calibration": [],
            "test": [],
            "unseen_variant": [],
        }

        main_groups = []
        for grp in groups_ordered:
            grp_items = group_runs[grp]
            if unseen_variant and any(item.variant == unseen_variant for item in grp_items):
                partitions["unseen_variant"].extend(item.pk for item in grp_items)
            else:
                main_groups.append(grp)

        n_groups = len(main_groups)
        for idx, grp in enumerate(main_groups):
            frac = idx / max(1, n_groups)
            if n_groups < 4:
                bucket = ["train", "validation", "test"][min(idx, 2)]
            elif frac < 0.55:
                bucket = "train"
            elif frac < 0.72:
                bucket = "validation"
            elif frac < 0.85:
                bucket = "calibration"
            else:
                bucket = "test"
            partitions[bucket].extend(item.pk for item in group_runs[grp])

        records: List[Dict[str, Any]] = []
        source_campaign_ids = sorted({r.campaign_id for r in runs if r.campaign_id is not None})
        source_execution_ids = [r.test_run_id for r in runs]

        for r in runs:
            records.append({
                "lab_run_id": r.pk,
                "test_run_id": r.test_run_id,
                "sequence_group_id": r.sequence_group_id,
                "attempt_number": r.attempt_number,
                "scenario_id": r.scenario_id,
                "variant": r.variant,
                "environment": r.environment,
                "workload_profile": r.workload_profile,
                "prediction_timestamp": r.prediction_timestamp.isoformat(),
                "features": dict(r.feature_snapshot or {}),
                "labels": {
                    "execution_outcome": r.execution_outcome,
                    "assertion_passed": r.assertion_passed,
                    "next_attempt_failure": r.next_attempt_failure_label,
                    "label_censored": r.label_censored,
                    "anomaly_label": r.anomaly_label,
                    "failure_class": r.failure_class,
                    "recovery_label": r.recovery_label,
                },
            })

        violations = validate_records_no_leakage(records, partitions)
        leakage_ok = len(violations) == 0

        outcome_counts = Counter(r.execution_outcome for r in runs)
        failure_class_counts = Counter(r.failure_class for r in runs)
        scenario_counts = Counter(r.scenario_id for r in runs)
        variant_counts = Counter(r.variant for r in runs)
        workload_counts = Counter(r.workload_profile for r in runs)
        censored_count = sum(1 for r in runs if r.label_censored)
        un_censored_next = [r.next_attempt_failure_label for r in runs if not r.label_censored and r.next_attempt_failure_label is not None]
        next_fail_count = sum(1 for y in un_censored_next if y == 1)

        recommendations = []
        if len(runs) < 30:
            recommendations.append("Collect additional Noir Lab campaigns across more sequences before relying on trained models.")
        if next_fail_count < 5:
            recommendations.append("Increase intermittent/defective scenarios so positive next-attempt failure labels are well-represented.")

        quality_report = {
            "total_attempts": len(runs),
            "valid_observations": sum(1 for r in runs if r.execution_outcome in ("passed", "failed")),
            "infrastructure_errors": outcome_counts.get("infrastructure_error", 0),
            "passed_assertions": outcome_counts.get("passed", 0),
            "failed_assertions": outcome_counts.get("failed", 0),
            "censored_next_attempt_labels": censored_count,
            "uncensored_next_attempt_labels": len(un_censored_next),
            "next_attempt_failure_prevalence": round(next_fail_count / len(un_censored_next), 4) if un_censored_next else None,
            "failure_class_distribution": dict(failure_class_counts),
            "scenario_distribution": dict(scenario_counts),
            "variant_distribution": dict(variant_counts),
            "workload_distribution": dict(workload_counts),
            "partition_sizes": {k: len(v) for k, v in partitions.items()},
            "leakage_check_passed": leakage_ok,
            "recommendations": recommendations,
        }

        payload_digest = hashlib.sha256(
            json.dumps({"records": records, "partitions": partitions}, sort_keys=True).encode("utf-8")
        ).hexdigest()

        latest_ver = (
            LabDatasetVersion.objects.filter(project=project, name=name).aggregate(m=Max("version"))["m"] or 0
        )
        return LabDatasetVersion.objects.create(
            project=project,
            created_by=user,
            version=latest_ver + 1,
            name=name,
            scenario_library_version="1.0.0",
            feature_schema_version=FEATURE_SCHEMA_VERSION,
            label_schema_version=LABEL_SCHEMA_VERSION,
            environment=environment,
            seed=seed,
            source_campaign_ids=source_campaign_ids,
            source_execution_ids=source_execution_ids,
            inclusion_criteria={"environment": environment},
            exclusion_criteria={"exclude_censored_from_binary_target": True},
            partitions=partitions,
            records=records,
            record_count=len(records),
            quality_report=quality_report,
            leakage_check_passed=leakage_ok,
            leakage_violations=violations,
            checksum_sha256=payload_digest,
        )

    def export_dataset(self, dataset: LabDatasetVersion, fmt: str = "jsonl") -> str:
        clean_fmt = fmt.lower().strip()
        if clean_fmt == "jsonl":
            return "\n".join(json.dumps(r, sort_keys=True) for r in (dataset.records or [])) + ("\n" if dataset.records else "")
        if clean_fmt == "csv":
            buf = io.StringIO()
            fieldnames = [
                "lab_run_id",
                "test_run_id",
                "sequence_group_id",
                "attempt_number",
                "scenario_id",
                "variant",
                "environment",
                "workload_profile",
                "execution_outcome",
                "next_attempt_failure",
                "label_censored",
                "failure_class",
                "features_json",
            ]
            writer = csv.DictWriter(buf, fieldnames=fieldnames)
            writer.writeheader()
            for rec in dataset.records or []:
                labels = rec.get("labels") or {}
                writer.writerow({
                    "lab_run_id": rec["lab_run_id"],
                    "test_run_id": rec["test_run_id"],
                    "sequence_group_id": rec["sequence_group_id"],
                    "attempt_number": rec["attempt_number"],
                    "scenario_id": rec["scenario_id"],
                    "variant": rec["variant"],
                    "environment": rec["environment"],
                    "workload_profile": rec["workload_profile"],
                    "execution_outcome": labels.get("execution_outcome"),
                    "next_attempt_failure": labels.get("next_attempt_failure") if labels.get("next_attempt_failure") is not None else "",
                    "label_censored": labels.get("label_censored"),
                    "failure_class": labels.get("failure_class"),
                    "features_json": json.dumps(rec.get("features") or {}, sort_keys=True),
                })
            return buf.getvalue()
        raise ValueError("Format must be 'jsonl' or 'csv'.")

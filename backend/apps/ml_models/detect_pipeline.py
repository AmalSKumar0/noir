"""Phase 14 Noir-Detect: Contextual statistical anomaly detection + calibrated IsolationForest novelty scoring."""

from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from sklearn.ensemble import IsolationForest

from apps.intelligence.contracts import Capability
from apps.telemetry.contracts import FEATURE_SCHEMA_VERSION
from apps.lab.models import LabDatasetVersion

from .artifacts import (
    compute_artifact_sha256,
    export_isolation_forest_json,
    score_isolation_forest_json,
    verify_artifact_integrity,
    valid_forest,
)
from .models import AnomalyBaseline, AnomalyEvent, ModelPromotionEvent, RegisteredModel

ANOMALY_FEATURE_KEYS: Tuple[str, ...] = (
    "current_mean_latency_ms",
    "current_error_rate_percent",
    "current_timeout_count",
    "target_memory_mb",
    "recovery_duration_s",
    "current_throughput_rps",
)


def _extract_anomaly_vector(features: Dict[str, Any], medians: Optional[Dict[str, float]] = None) -> np.ndarray:
    vals = []
    for k in ANOMALY_FEATURE_KEYS:
        v = features.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and np.isfinite(float(v)):
            vals.append(float(v))
        else:
            vals.append(float((medians or {}).get(k, 0.0)))
    return np.asarray(vals, dtype=float)


class NoirDetectTrainer:
    """Builds contextual statistical baselines & trains calibrated IsolationForest on verified normal telemetry."""

    @transaction.atomic
    def train_from_dataset(
        self,
        project,
        user,
        dataset: LabDatasetVersion,
        name: str = "noir-detect-iforest",
        contamination: float = 0.05,
    ) -> Dict[str, Any]:
        if dataset.project_id != project.pk:
            raise ValueError("Dataset belongs to a different project.")

        train_ids = set((dataset.partitions or {}).get("train") or [])
        cal_ids = set((dataset.partitions or {}).get("calibration") or [])

        test_ids = set((dataset.partitions or {}).get("test") or [])
        if not dataset.leakage_check_passed or train_ids & cal_ids or test_ids & (train_ids | cal_ids):
            raise ValueError("Noir-Detect requires leakage-checked, disjoint evaluation partitions.")

        normal_train: List[Dict[str, Any]] = []
        normal_cal: List[Dict[str, Any]] = []
        abnormal_cal: List[Dict[str, Any]] = []

        for rec in dataset.records or []:
            lbl = (rec.get("labels") or {}).get("anomaly_label")
            rid = rec.get("lab_run_id")
            if rid in train_ids and lbl == "normal":
                normal_train.append(rec)
            elif rid in cal_ids:
                if lbl == "normal":
                    normal_cal.append(rec)
                elif lbl == "abnormal":
                    abnormal_cal.append(rec)

        calibration_source = "calibration"
        if not normal_cal and normal_train:
            # Reserve the most recent normal sequence before fitting preprocessing or trees.
            last_group = normal_train[-1].get("sequence_group_id")
            if last_group:
                normal_cal = [r for r in normal_train if r.get("sequence_group_id") == last_group]
                normal_train = [r for r in normal_train if r.get("sequence_group_id") != last_group]
                calibration_source = "reserved_training_sequence"
        if len(normal_train) < 4:
            raise ValueError(
                "Need at least 4 verified normal observations to fit Noir-Detect baseline and IsolationForest."
            )

        # Build contextual baselines grouped by (scenario_id, workload_profile, fault_type)
        grouped: Dict[Tuple[str, str, str], List[Dict[str, Any]]] = {}
        for rec in normal_train:
            feats = rec.get("features") or {}
            key = (
                str(rec.get("scenario_id") or "default"),
                str(rec.get("workload_profile") or "steady"),
                str(feats.get("fault_type") or "none"),
            )
            grouped.setdefault(key, []).append(rec)

        baselines_created = 0
        for (scenario_id, w_prof, f_type), items in grouped.items():
            stats: Dict[str, Dict[str, float]] = {}
            for k in ANOMALY_FEATURE_KEYS:
                vals = [
                    float((it.get("features") or {}).get(k))
                    for it in items
                    if isinstance((it.get("features") or {}).get(k), (int, float))
                    and not isinstance((it.get("features") or {}).get(k), bool)
                ]
                if vals:
                    arr = np.asarray(vals, dtype=float)
                    med = float(np.median(arr))
                    mad = float(np.median(np.abs(arr - med)))
                    q25, q75 = float(np.percentile(arr, 25)), float(np.percentile(arr, 75))
                    stats[k] = {
                        "median": round(med, 5),
                        "mad": round(mad, 5),
                        "q25": round(q25, 5),
                        "q75": round(q75, 5),
                        "iqr": round(max(0.0, q75 - q25), 5),
                        "mean": round(float(np.mean(arr)), 5),
                        "std": round(float(np.std(arr)), 5),
                    }
            AnomalyBaseline.objects.update_or_create(
                project=project,
                environment=dataset.environment,
                scenario_or_test_id=f"lab::{scenario_id}",
                workload_profile=w_prof,
                fault_type=f_type,
                defaults={"sample_count": len(items), "metric_stats": stats},
            )
            baselines_created += 1

        medians: Dict[str, float] = {}
        means: Dict[str, float] = {}
        stds: Dict[str, float] = {}
        for k in ANOMALY_FEATURE_KEYS:
            vals = [
                float((r.get("features") or {}).get(k))
                for r in normal_train
                if isinstance((r.get("features") or {}).get(k), (int, float))
                and not isinstance((r.get("features") or {}).get(k), bool)
            ]
            arr = np.asarray(vals, dtype=float) if vals else np.asarray([0.0])
            medians[k] = float(np.median(arr))
            means[k] = float(np.mean(arr))
            s = float(np.std(arr))
            stds[k] = s if s > 1e-6 else 0.5

        def _scale(recs: Sequence[Dict[str, Any]], jitter_constant: bool = False) -> np.ndarray:
            rows = []
            for r in recs:
                raw_vec = _extract_anomaly_vector(r.get("features") or {}, medians)
                scaled = [(raw_vec[i] - means[k]) / stds[k] for i, k in enumerate(ANOMALY_FEATURE_KEYS)]
                rows.append(scaled)
            mat = np.asarray(rows, dtype=float)
            if jitter_constant and len(mat) > 1:
                # Constant normal features (e.g. 0% errors) would otherwise never be split by IsolationForest.
                rng = np.random.default_rng(42)
                for col_idx in range(mat.shape[1]):
                    if np.std(mat[:, col_idx]) <= 1e-6:
                        mat[:, col_idx] += rng.normal(0.0, 1e-3, size=len(mat))
            return mat

        x_train = _scale(normal_train, jitter_constant=True)
        iforest = IsolationForest(
            n_estimators=60,
            max_samples=min(128, len(x_train)),
            contamination=contamination,
            random_state=42,
        )
        iforest.fit(x_train)

        # Calibrate anomaly score threshold for low false-positive rate on calibration normal observations
        if not normal_cal:
            raise ValueError("Independent normal calibration samples required.")
        cal_ref = normal_cal
        x_cal = _scale(cal_ref)
        artifact_json = export_isolation_forest_json(
            iforest, list(ANOMALY_FEATURE_KEYS),
            {"medians": medians, "means": means, "stds": stds}, threshold_score=0.0,
        )
        # Calibrate the exact representation that will serve inference.
        cal_scores = score_isolation_forest_json(artifact_json, x_cal)
        threshold_score = float(np.percentile(cal_scores, 95))
        artifact_json["anomaly_threshold_score"] = threshold_score
        artifact_sha = compute_artifact_sha256(artifact_json)

        cal_fp_rate = float(np.mean(cal_scores > threshold_score)) if len(cal_scores) else 0.0
        detection_recall = None
        if abnormal_cal:
            ab_scores = score_isolation_forest_json(artifact_json, _scale(abnormal_cal))
            detection_recall = round(float(np.mean(ab_scores > threshold_score)), 4)

        test_records = [r for r in dataset.records if r.get("lab_run_id") in test_ids
                        and (r.get("labels") or {}).get("anomaly_label") in ("normal", "abnormal")]
        counts = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
        if test_records:
            scores = score_isolation_forest_json(artifact_json, _scale(test_records))
            for record, score in zip(test_records, scores):
                positive = record["labels"]["anomaly_label"] == "abnormal"
                if score > threshold_score:
                    counts["tp" if positive else "fp"] += 1
                else:
                    counts["fn" if positive else "tn"] += 1
        tp, fp, fn, tn = (counts[k] for k in ("tp", "fp", "fn", "tn"))

        def ratio(n, d):
            return round(n / d, 4) if d else None

        test_metrics = {
            "threshold_score": round(threshold_score, 6), "confusion_matrix": counts,
            "normal_support": tn + fp, "abnormal_support": tp + fn,
            "false_positive_rate": ratio(fp, tn + fp), "false_negative_rate": ratio(fn, fn + tp),
            "detection_recall": ratio(tp, tp + fn), "precision": ratio(tp, tp + fp),
            "f1": ratio(2 * tp, 2 * tp + fp + fn),
        }
        validation_passed = bool(detection_recall is not None and detection_recall >= 0.5
                                 and tp + fn and tn + fp and 2 * tp >= tp + fn
                                 and fp / (tn + fp) <= 0.1)
        lifecycle_state = (
            RegisteredModel.LifecycleState.VALIDATED
            if validation_passed
            else RegisteredModel.LifecycleState.VALIDATION_FAILED
        )

        with transaction.atomic():
            latest_ver = (
                RegisteredModel.objects.filter(
                    project=project,
                    capability=Capability.NOIR_DETECT,
                    name=name,
                ).aggregate(m=Max("version"))["m"]
                or 0
            )
            model = RegisteredModel.objects.create(
                project=project,
                created_by=user,
                capability=Capability.NOIR_DETECT,
                name=name,
                version=latest_ver + 1,
                algorithm="isolation_forest",
                lifecycle_state=lifecycle_state,
                is_champion=False,
                dataset_version=dataset,
                feature_schema_version=dataset.feature_schema_version,
                training_config={"contamination": contamination, "normal_train_samples": len(normal_train)},
                calibration_metrics={
                    "threshold_score": round(threshold_score, 6),
                    "calibration_normal_samples": len(cal_ref),
                    "normal_calibration_source": calibration_source,
                    "normal_calibration_run_ids": [r["lab_run_id"] for r in cal_ref],
                    "calibration_false_positive_rate": round(cal_fp_rate, 4),
                    "calibration_abnormal_samples": len(abnormal_cal),
                    "calibration_detection_recall": detection_recall,
                    "validation_passed": validation_passed,
                },
                test_metrics=test_metrics,
                artifact_json=artifact_json,
                artifact_sha256=artifact_sha,
            )
            ModelPromotionEvent.objects.create(
                model=model,
                actor=user,
                from_state=RegisteredModel.LifecycleState.REGISTERED,
                to_state=lifecycle_state,
                reason=(
                    "Trained IsolationForest + contextual baselines on verified normal Noir Lab telemetry."
                    if validation_passed
                    else "Insufficient independent class support or failed calibration/test acceptance criteria."
                ),
                metrics_snapshot=model.calibration_metrics,
            )
        return {"model": model, "baselines_created": baselines_created}


class AnomalyDetector:
    """Combines statistical MAD/IQR/trend checks with pure-JSON IsolationForest scoring."""

    def assess(
        self,
        project,
        test_id: str,
        environment: str,
        features: Dict[str, Any],
        workload_profile: str = "steady",
        fault_type: str = "none",
        fault_expected: bool = False,
        test_run=None,
        campaign=None,
        persist_event: bool = True,
    ) -> Dict[str, Any]:
        baseline = (
            AnomalyBaseline.objects.filter(
                project=project,
                environment=environment,
                scenario_or_test_id=test_id,
                workload_profile=workload_profile,
                fault_type=fault_type,
            ).first()
            or AnomalyBaseline.objects.filter(
                project=project,
                environment=environment,
                scenario_or_test_id=test_id,
            ).first()
        )

        stat_findings: List[Dict[str, Any]] = []
        max_stat_severity = 0.0
        anomaly_type = "multivariate_novelty"

        if baseline and baseline.metric_stats:
            for metric_name, b_stats in baseline.metric_stats.items():
                obs_val = features.get(metric_name)
                if not isinstance(obs_val, (int, float)) or isinstance(obs_val, bool):
                    continue
                med = float(b_stats.get("median", 0.0))
                mad = max(float(b_stats.get("mad", 0.0)), max(abs(med) * 0.1, 1.0))
                z_mad = abs(float(obs_val) - med) / (1.4826 * mad)
                if z_mad >= 3.5:
                    sev = min(1.0, z_mad / 10.0)
                    max_stat_severity = max(max_stat_severity, sev)
                    if "latency" in metric_name:
                        anomaly_type = "latency_spike"
                    elif "error" in metric_name:
                        anomaly_type = "error_rate_drift"
                    elif "memory" in metric_name:
                        anomaly_type = "memory_leak_trend"
                    elif "recovery" in metric_name:
                        anomaly_type = "recovery_delay"
                    stat_findings.append({
                        "metric": metric_name,
                        "observed": round(float(obs_val), 4),
                        "baseline_median": med,
                        "mad_z_score": round(z_mad, 3),
                    })

        # Sustained memory growth trend check from temporal extractor
        mem_growth = features.get("memory_growth_mb")
        if isinstance(mem_growth, (int, float)) and not isinstance(mem_growth, bool) and float(mem_growth) > 5.0:
            max_stat_severity = max(max_stat_severity, min(1.0, float(mem_growth) / 25.0))
            anomaly_type = "memory_leak_trend"
            stat_findings.append({"metric": "memory_growth_mb", "observed": float(mem_growth), "rule": "sustained_growth"})

        model = (
            RegisteredModel.objects.filter(
                project=project,
                capability=Capability.NOIR_DETECT,
                lifecycle_state=RegisteredModel.LifecycleState.ACTIVE,
            )
            .order_by("-is_champion", "-version")
            .first()
        )
        iforest_score: Optional[float] = None
        iforest_threshold: Optional[float] = None
        iforest_flagged = False
        fallback_reason = None
        if model and (model.feature_schema_version != FEATURE_SCHEMA_VERSION
                      or not verify_artifact_integrity(model.artifact_json, model.artifact_sha256)
                      or not valid_forest(model.artifact_json, ANOMALY_FEATURE_KEYS)):
            fallback_reason = "Rejected detector artifact or incompatible feature schema."
            model = None
        if model:
            art = model.artifact_json
            scaler = art.get("scaler") or {}
            medians = scaler.get("medians") or {}
            means = scaler.get("means") or {}
            stds = scaler.get("stds") or {}
            raw = _extract_anomaly_vector(features, medians)
            scaled = np.asarray(
                [[(raw[i] - float(means.get(k, 0.0))) / max(float(stds.get(k, 1.0)), 1e-6) for i, k in enumerate(ANOMALY_FEATURE_KEYS)]],
                dtype=float,
            )
            score_val = float(score_isolation_forest_json(art, scaled)[0])
            iforest_score = round(score_val, 6)
            iforest_threshold = float(art.get("anomaly_threshold_score") or 0.65)
            iforest_flagged = score_val > iforest_threshold

        # Combine normalized severity score [0..1] (explicitly distinct from failure probability!)
        ml_sev = 0.0
        if iforest_score is not None and iforest_threshold is not None and iforest_threshold > 0:
            if iforest_flagged:
                ml_sev = min(1.0, max(0.55, 0.55 + (iforest_score - iforest_threshold) * 2.0))
            else:
                ml_sev = min(0.49, (iforest_score / iforest_threshold) * 0.45)

        severity_score = round(max(max_stat_severity, ml_sev), 4)
        if severity_score >= 0.80:
            sev_label = AnomalyEvent.Severity.CRITICAL
        elif severity_score >= 0.65:
            sev_label = AnomalyEvent.Severity.HIGH
        elif severity_score >= 0.45:
            sev_label = AnomalyEvent.Severity.MEDIUM
        else:
            sev_label = AnomalyEvent.Severity.LOW

        # Expected fault reaction reduces unexpected anomaly flag unless critical sustained anomaly/leak occurs
        expected_during_fault = bool(fault_expected and anomaly_type in ("latency_spike", "error_rate_drift"))
        anomaly_detected = bool((stat_findings or iforest_flagged) and severity_score >= 0.50 and not expected_during_fault)

        method = (
            "hybrid"
            if (stat_findings and iforest_flagged)
            else ("isolation_forest" if iforest_flagged else "statistical")
        )
        explanation = {
            "stat_findings": stat_findings,
            "fallback_reason": fallback_reason,
            "isolation_forest_score": iforest_score,
            "isolation_forest_threshold": iforest_threshold,
            "expected_during_fault": expected_during_fault,
            "note": "severity_score measures anomaly deviation intensity [0..1], NOT probability of failure.",
        }

        event_obj = None
        if persist_event and anomaly_detected:
            existing = AnomalyEvent.objects.filter(
                project=project,
                environment=environment,
                test_id=test_id,
                anomaly_type=anomaly_type,
                status__in=[AnomalyEvent.Status.DETECTED, AnomalyEvent.Status.ONGOING],
            ).first()
            if existing:
                existing.status = AnomalyEvent.Status.ONGOING
                existing.occurrence_count += 1
                existing.severity_score = max(existing.severity_score, severity_score)
                existing.severity_label = sev_label
                existing.observed_metrics = {k: features.get(k) for k in ANOMALY_FEATURE_KEYS if k in features}
                existing.explanation = explanation
                existing.save()
                event_obj = existing
            else:
                event_obj = AnomalyEvent.objects.create(
                    project=project,
                    test_run=test_run,
                    campaign=campaign,
                    registered_model=model,
                    environment=environment,
                    test_id=test_id,
                    status=AnomalyEvent.Status.DETECTED,
                    detection_method=method,
                    anomaly_type=anomaly_type,
                    severity_score=severity_score,
                    severity_label=sev_label,
                    expected_during_fault=expected_during_fault,
                    observed_metrics={k: features.get(k) for k in ANOMALY_FEATURE_KEYS if k in features},
                    baseline_context=(baseline.metric_stats if baseline else {}),
                    explanation=explanation,
                )

        return {
            "anomaly_detected": anomaly_detected,
            "expected_during_fault": expected_during_fault,
            "detection_method": method,
            "anomaly_type": anomaly_type,
            "severity_score": severity_score,
            "severity_label": sev_label,
            "model_version": model.version_label if model else None,
            "event_id": event_obj.pk if event_obj else None,
            "explanation": explanation,
        }

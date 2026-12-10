"""Phase 12 MLOps monitoring: shadow prediction accuracy, performance drift, and auto-quarantine hooks."""

from typing import Any, Dict, Optional

from .baselines import compute_binary_classification_metrics
from .drift import compute_ks_test, compute_psi
from .models import ModelDriftReport, RegisteredModel, ShadowPredictionRecord
from .registry import transition_model_state


def evaluate_model_monitoring(
    project,
    model: RegisteredModel,
    auto_quarantine_on_severe_degradation: bool = False,
    actor=None,
) -> ModelDriftReport:
    ref_stats = ((model.artifact_json or {}).get("train_reference_stats") or {}).get("numeric_quantiles") or {}
    shadows = list(
        ShadowPredictionRecord.objects.filter(
            project=project,
            registered_model=model,
            status=ShadowPredictionRecord.AvailabilityState.AVAILABLE,
        ).order_by("-created_at")[:500]
    )

    psi_scores: Dict[str, float] = {}
    ks_pvalues: Dict[str, float] = {}
    for feat_name, ref_vals in ref_stats.items():
        cur_vals = []
        for s in shadows:
            v = (s.feature_vector or {}).get(feat_name)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                cur_vals.append(float(v))
        if len(ref_vals) >= 4 and len(cur_vals) >= 4:
            psi_scores[feat_name] = compute_psi(ref_vals, cur_vals)
            _, p_val = compute_ks_test(ref_vals, cur_vals)
            ks_pvalues[feat_name] = p_val

    max_psi = max(psi_scores.values()) if psi_scores else 0.0
    labeled_shadows = [
        s for s in shadows if s.observed_outcome in (0, 1) and s.calibrated_probability is not None
    ]
    perf_metrics: Dict[str, Any] = {}
    if labeled_shadows:
        perf_metrics = compute_binary_classification_metrics(
            [int(s.observed_outcome) for s in labeled_shadows],
            [float(s.calibrated_probability) for s in labeled_shadows],
        )

    alert_level = "none"
    drift_detected = False
    recommendation = "Model telemetry matches training reference distribution."

    baseline_brier = (model.test_metrics or {}).get("brier_score")
    live_brier = perf_metrics.get("brier_score")
    severe_perf_drop = (
        baseline_brier is not None
        and live_brier is not None
        and live_brier > (baseline_brier + 0.15)
        and len(labeled_shadows) >= 10
    )

    if severe_perf_drop or max_psi >= 0.35:
        alert_level = "critical"
        drift_detected = True
        recommendation = (
            "Severe distribution or calibration drift detected; quarantine model and fall back to deterministic fixed budget."
        )
        if auto_quarantine_on_severe_degradation and model.lifecycle_state in (
            RegisteredModel.LifecycleState.ACTIVE,
            RegisteredModel.LifecycleState.SHADOW_DEPLOYED,
            RegisteredModel.LifecycleState.APPROVED,
        ):
            transition_model_state(
                model.pk,
                RegisteredModel.LifecycleState.QUARANTINED,
                actor=actor,
                reason=f"Auto-quarantined by MLOps monitor (max_psi={max_psi}, live_brier={live_brier}).",
            )
    elif max_psi >= 0.20:
        alert_level = "warning"
        drift_detected = True
        recommendation = "Moderate feature drift detected (PSI >= 0.20); schedule fresh Noir Lab validation."

    return ModelDriftReport.objects.create(
        project=project,
        registered_model=model,
        reference_dataset=model.dataset_version,
        sample_count=len(shadows),
        feature_psi_scores=psi_scores,
        feature_ks_pvalues=ks_pvalues,
        max_psi=round(max_psi, 6),
        drift_detected=drift_detected,
        performance_metrics=perf_metrics,
        alert_level=alert_level,
        recommendation=recommendation,
    )

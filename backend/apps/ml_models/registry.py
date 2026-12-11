"""Phase 12 Model Registry & Lifecycle Management (Noir-Learn): transitions, promotion, rollback, champion-vs-challenger."""

from typing import Any, Dict, Optional

from django.db import transaction
from django.utils import timezone

from .artifacts import valid_forest, verify_artifact_integrity
from .predict_pipeline import valid_predict_artifact
from .detect_pipeline import ANOMALY_FEATURE_KEYS
from apps.telemetry.contracts import FEATURE_SCHEMA_VERSION
from .models import ModelPromotionEvent, RegisteredModel

State = RegisteredModel.LifecycleState

ALLOWED_MODEL_TRANSITIONS: Dict[str, tuple] = {
    State.REGISTERED: (State.VALIDATING, State.ARCHIVED),
    State.VALIDATING: (State.VALIDATED, State.VALIDATION_FAILED, State.QUARANTINED),
    State.VALIDATED: (State.APPROVED, State.DEPRECATED, State.QUARANTINED, State.ARCHIVED),
    State.VALIDATION_FAILED: (State.QUARANTINED, State.ARCHIVED),
    State.APPROVED: (State.SHADOW_DEPLOYED, State.ACTIVE, State.DEPRECATED, State.QUARANTINED),
    State.SHADOW_DEPLOYED: (State.ACTIVE, State.DEPRECATED, State.QUARANTINED),
    State.ACTIVE: (State.DEPRECATED, State.QUARANTINED),
    State.DEPRECATED: (State.ACTIVE, State.SHADOW_DEPLOYED, State.ARCHIVED, State.QUARANTINED),
    State.QUARANTINED: (State.ARCHIVED,),
    State.ARCHIVED: (),
}


class ModelLifecycleError(ValueError):
    """Raised on invalid model lifecycle transitions, tampering, or quarantine violations."""


def transition_model_state(
    model_id: int,
    to_state: str,
    actor=None,
    reason: str = "",
) -> RegisteredModel:
    with transaction.atomic():
        model = RegisteredModel.objects.select_for_update().get(pk=model_id)
        from_state = model.lifecycle_state
        allowed = ALLOWED_MODEL_TRANSITIONS.get(from_state, ())
        if to_state not in allowed:
            raise ModelLifecycleError(
                f"Invalid model lifecycle transition {from_state} -> {to_state} for {model.version_label}."
            )

        if to_state in (State.APPROVED, State.SHADOW_DEPLOYED, State.ACTIVE):
            artifact = model.artifact_json
            if not verify_artifact_integrity(artifact, model.artifact_sha256):
                raise ModelLifecycleError("Artifact integrity verification failed.")
            if model.capability == RegisteredModel.CapabilityChoice.NOIR_PREDICT:
                compatible = valid_predict_artifact(artifact, FEATURE_SCHEMA_VERSION)
            elif model.capability == RegisteredModel.CapabilityChoice.NOIR_DETECT:
                compatible = valid_forest(artifact, ANOMALY_FEATURE_KEYS)
            else:
                compatible = False
            if not compatible or model.feature_schema_version != FEATURE_SCHEMA_VERSION:
                raise ModelLifecycleError("Incompatible model artifact.")

        if to_state == State.APPROVED:
            model.approved_by = actor
            model.approved_at = timezone.now()

        if to_state == State.ACTIVE:
            RegisteredModel.objects.filter(
                project=model.project,
                capability=model.capability,
                lifecycle_state=State.ACTIVE,
            ).exclude(pk=model.pk).update(lifecycle_state=State.DEPRECATED, is_champion=False)
            model.is_champion = True
            model.deployed_at = timezone.now()
        elif to_state in (State.DEPRECATED, State.QUARANTINED, State.ARCHIVED):
            model.is_champion = False
            if to_state == State.QUARANTINED and reason:
                model.quarantine_reason = reason

        model.lifecycle_state = to_state
        model.save()
        ModelPromotionEvent.objects.create(
            model=model,
            actor=actor,
            from_state=from_state,
            to_state=to_state,
            reason=reason or f"Transitioned {from_state} -> {to_state}.",
            metrics_snapshot={"test_metrics": model.test_metrics},
        )
        return model


def compare_champion_vs_challenger(
    project,
    challenger: RegisteredModel,
    champion: Optional[RegisteredModel] = None,
) -> Dict[str, Any]:
    if champion is None:
        champion = (
            RegisteredModel.objects.filter(
                project=project,
                capability=challenger.capability,
                lifecycle_state=State.ACTIVE,
            )
            .exclude(pk=challenger.pk)
            .order_by("-version")
            .first()
        )

    c_metrics = challenger.test_metrics or {}
    if champion is None:
        baseline_const = (challenger.baseline_metrics or {}).get("constant_prevalence") or {}
        c_brier = c_metrics.get("brier_score")
        b_brier = baseline_const.get("brier_score")
        beats_baseline = (
            c_brier is not None and b_brier is not None and c_brier <= b_brier
        )
        return {
            "has_champion": False,
            "challenger": challenger.version_label,
            "champion": None,
            "challenger_test_metrics": c_metrics,
            "constant_baseline_brier": b_brier,
            "promotion_recommended": bool(beats_baseline),
            "summary": (
                "Challenger outperforms or matches constant baseline with no existing active champion."
                if beats_baseline
                else "Challenger did not improve Brier score over constant baseline."
            ),
        }

    champ_metrics = champion.test_metrics or {}
    brier_delta = (
        round((c_metrics["brier_score"] - champ_metrics["brier_score"]), 6)
        if c_metrics.get("brier_score") is not None and champ_metrics.get("brier_score") is not None
        else None
    )
    auc_delta = (
        round((c_metrics["roc_auc"] - champ_metrics["roc_auc"]), 6)
        if c_metrics.get("roc_auc") is not None and champ_metrics.get("roc_auc") is not None
        else None
    )
    better = False
    if brier_delta is not None and brier_delta <= 0.0:
        better = True
    elif auc_delta is not None and auc_delta > 0.0:
        better = True

    return {
        "has_champion": True,
        "champion": champion.version_label,
        "challenger": challenger.version_label,
        "champion_test_metrics": champ_metrics,
        "challenger_test_metrics": c_metrics,
        "brier_delta": brier_delta,
        "roc_auc_delta": auc_delta,
        "promotion_recommended": better,
        "summary": (
            f"Challenger {challenger.version_label} is eligible to replace champion {champion.version_label}."
            if better
            else f"Champion {champion.version_label} outperforms challenger {challenger.version_label}."
        ),
    }


def rollback_to_version(
    project,
    capability: str,
    target_model_id: Optional[int] = None,
    actor=None,
    reason: str = "Manual operator rollback",
) -> RegisteredModel:
    if target_model_id is not None:
        target = RegisteredModel.objects.get(pk=target_model_id, project=project, capability=capability)
    else:
        target = (
            RegisteredModel.objects.filter(
                project=project,
                capability=capability,
                lifecycle_state__in=[State.DEPRECATED, State.APPROVED, State.SHADOW_DEPLOYED],
            )
            .order_by("-deployed_at", "-version")
            .first()
        )
        if target is None:
            raise ModelLifecycleError("No prior non-quarantined rollback version exists.")

    if target.lifecycle_state == State.QUARANTINED:
        raise ModelLifecycleError("Quarantined model versions cannot be reactivated via rollback.")

    return transition_model_state(target.pk, State.ACTIVE, actor=actor, reason=reason)

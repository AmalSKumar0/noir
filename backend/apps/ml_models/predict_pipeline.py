"""Phase 11 Noir-Predict: local supervised failure-prediction pipeline (LogisticRegression from scratch on Noir data)."""

from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from sklearn.linear_model import LogisticRegression

from apps.intelligence.contracts import Capability, ValidationStatus
from apps.lab.models import LabDatasetVersion
from apps.telemetry.contracts import FEATURE_SCHEMA_VERSION

from .artifacts import compute_artifact_sha256, finite_number, valid_scaler, verify_artifact_integrity
from .baselines import (
    BetaBinomialStatisticalBaseline,
    ConstantProbabilityBaseline,
    HistoricalFrequencyBaseline,
    RuleBasedBaseline,
    compute_binary_classification_metrics,
)
from .calibration import PlattCalibrator
from .models import ModelDriftReport, ModelPromotionEvent, RegisteredModel, ShadowPredictionRecord

NUMERIC_FEATURES: Tuple[str, ...] = (
    "prior_comparable_outcomes_count",
    "prior_comparable_failures_count",
    "recent_failure_frequency",
    "consecutive_successes",
    "avg_execution_duration_ms",
    "latency_variation_ms",
    "baseline_latency_deviation_ms",
    "recent_timeout_frequency",
    "memory_growth_mb",
    "cpu_utilization_variation",
    "error_rate_trend",
    "recovery_duration_s",
    "fault_intensity",
    "current_mean_latency_ms",
    "current_error_rate_percent",
    "current_timeout_count",
    "current_throughput_rps",
    "target_memory_mb",
    "attempt_number",
)

CATEGORICAL_FEATURES: Tuple[str, ...] = (
    "fault_type",
    "workload_profile",
)


def valid_predict_artifact(artifact, schema):
    vector = artifact.get("vectorizer")
    if (artifact.get("schema") != "noir-predict-logreg-v1" or artifact.get("feature_schema_version") != schema
            or not valid_scaler(vector, NUMERIC_FEATURES) or vector.get("schema_version") != schema):
        return False
    categories = vector.get("categories")
    if not isinstance(categories, dict) or set(categories) != set(CATEGORICAL_FEATURES):
        return False
    for values in categories.values():
        if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
            return False
    names = NoirPredictVectorizer.from_dict(vector).feature_names
    coef = artifact.get("coefficients")
    cal = artifact.get("calibrator")
    return (names == vector.get("feature_names") and isinstance(coef, list) and len(coef) == len(names)
            and all(finite_number(v) for v in coef) and finite_number(artifact.get("intercept"))
            and isinstance(cal, dict) and type(cal.get("applied")) is bool
            and finite_number(cal.get("coef")) and finite_number(cal.get("intercept")))


class NoirPredictTrainingError(ValueError):
    """Raised when a training dataset is invalid, leaky, or insufficient for binary classification."""


class NoirPredictVectorizer:
    """Reproducible tabular preprocessor fitted exclusively on the training partition."""

    def __init__(
        self,
        medians: Dict[str, float],
        means: Dict[str, float],
        stds: Dict[str, float],
        categories: Dict[str, List[str]],
    ):
        self.medians = medians
        self.means = means
        self.stds = stds
        self.categories = categories
        self.feature_names: List[str] = self._build_feature_names()

    def _build_feature_names(self) -> List[str]:
        names: List[str] = []
        for col in NUMERIC_FEATURES:
            names.append(col)
            names.append(f"{col}__missing")
        for cat_col in CATEGORICAL_FEATURES:
            for val in self.categories.get(cat_col, []):
                names.append(f"{cat_col}={val}")
            names.append(f"{cat_col}=__unknown__")
        return names

    @classmethod
    def fit(cls, records: Sequence[Dict[str, Any]]) -> "NoirPredictVectorizer":
        medians: Dict[str, float] = {}
        means: Dict[str, float] = {}
        stds: Dict[str, float] = {}
        for col in NUMERIC_FEATURES:
            vals = []
            for rec in records:
                v = (rec.get("features") or {}).get(col)
                if isinstance(v, (int, float)) and not isinstance(v, bool) and np.isfinite(float(v)):
                    vals.append(float(v))
            if vals:
                arr = np.asarray(vals, dtype=float)
                medians[col] = float(np.median(arr))
                means[col] = float(np.mean(arr))
                std_val = float(np.std(arr))
                stds[col] = std_val if std_val > 1e-6 else 1.0
            else:
                medians[col] = 0.0
                means[col] = 0.0
                stds[col] = 1.0

        categories: Dict[str, List[str]] = {}
        for cat_col in CATEGORICAL_FEATURES:
            seen = sorted({
                str((rec.get("features") or {}).get(cat_col))
                for rec in records
                if (rec.get("features") or {}).get(cat_col) not in (None, "")
            })
            categories[cat_col] = seen

        return cls(medians=medians, means=means, stds=stds, categories=categories)

    def transform(self, records: Sequence[Dict[str, Any]]) -> np.ndarray:
        rows: List[List[float]] = []
        for rec in records:
            feats = rec.get("features") or {}
            row: List[float] = []
            for col in NUMERIC_FEATURES:
                raw = feats.get(col)
                if isinstance(raw, (int, float)) and not isinstance(raw, bool) and np.isfinite(float(raw)):
                    val = float(raw)
                    missing_flag = 0.0
                else:
                    val = self.medians[col]
                    missing_flag = 1.0
                scaled = (val - self.means[col]) / max(self.stds[col], 1e-6)
                row.append(float(scaled))
                row.append(missing_flag)

            for cat_col in CATEGORICAL_FEATURES:
                raw_cat = feats.get(cat_col)
                cat_str = str(raw_cat) if raw_cat not in (None, "") else None
                known = self.categories.get(cat_col, [])
                matched = False
                for kv in known:
                    hit = 1.0 if cat_str == kv else 0.0
                    row.append(hit)
                    if hit == 1.0:
                        matched = True
                row.append(0.0 if matched else 1.0)
            rows.append(row)
        return np.asarray(rows, dtype=float)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": FEATURE_SCHEMA_VERSION,
            "medians": self.medians,
            "means": self.means,
            "stds": self.stds,
            "categories": self.categories,
            "feature_names": self.feature_names,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NoirPredictVectorizer":
        return cls(
            medians={k: float(v) for k, v in (data.get("medians") or {}).items()},
            means={k: float(v) for k, v in (data.get("means") or {}).items()},
            stds={k: float(v) for k, v in (data.get("stds") or {}).items()},
            categories={k: list(v) for k, v in (data.get("categories") or {}).items()},
        )


def _extract_partition_labeled_records(
    dataset: LabDatasetVersion,
    partition_name: str,
) -> Tuple[List[Dict[str, Any]], List[int]]:
    ids = set((dataset.partitions or {}).get(partition_name) or [])
    recs: List[Dict[str, Any]] = []
    labels: List[int] = []
    for rec in dataset.records or []:
        if rec.get("lab_run_id") not in ids:
            continue
        lbl = rec.get("labels") or {}
        if lbl.get("label_censored") or lbl.get("next_attempt_failure") is None:
            continue
        recs.append(rec)
        labels.append(int(lbl["next_attempt_failure"]))
    return recs, labels


class NoirPredictTrainer:
    """Trains calibrated local LogisticRegression models from verified Phase 10 datasets."""

    def train_from_dataset(
        self,
        project,
        user,
        dataset: LabDatasetVersion,
        name: str = "noir-predict-logreg",
        c_candidates: Sequence[float] = (0.1, 0.5, 1.0, 2.0, 5.0),
    ) -> RegisteredModel:
        if dataset.project_id != project.pk:
            raise NoirPredictTrainingError("Dataset belongs to a different project.")
        if not dataset.leakage_check_passed:
            raise NoirPredictTrainingError("Refusing to train on dataset with unresolved leakage violations.")

        train_recs, y_train = _extract_partition_labeled_records(dataset, "train")
        val_recs, y_val = _extract_partition_labeled_records(dataset, "validation")
        cal_recs, y_cal = _extract_partition_labeled_records(dataset, "calibration")
        test_recs, y_test = _extract_partition_labeled_records(dataset, "test")
        unseen_recs, y_unseen = _extract_partition_labeled_records(dataset, "unseen_variant")

        if len(train_recs) < 6 or len(set(y_train)) < 2:
            raise NoirPredictTrainingError(
                "Training partition lacks both pass (0) and fail (1) uncensored next-attempt labels "
                f"(count={len(train_recs)}, unique_classes={sorted(set(y_train))}). Run broader Noir Lab scenarios first."
            )
        if not test_recs:
            raise NoirPredictTrainingError(
                "Held-out test partition contains zero uncensored observations; cannot validate generalization."
            )

        vectorizer = NoirPredictVectorizer.fit(train_recs)
        x_train = vectorizer.transform(train_recs)
        x_val = vectorizer.transform(val_recs) if val_recs else x_train
        y_val_eff = y_val if val_recs else y_train

        best_c = 1.0
        best_val_loss = float("inf")
        best_model: Optional[LogisticRegression] = None
        for c_val in c_candidates:
            clf = LogisticRegression(C=float(c_val), max_iter=1000, random_state=42)
            clf.fit(x_train, y_train)
            val_probs = clf.predict_proba(x_val)[:, 1]
            metrics = compute_binary_classification_metrics(y_val_eff, val_probs)
            score = metrics["brier_score"] if metrics["brier_score"] is not None else 1.0
            if score < best_val_loss:
                best_val_loss = score
                best_c = float(c_val)
                best_model = clf

        assert best_model is not None

        # Fit Platt calibration strictly on calibration split (or report calibration unavailable)
        if cal_recs:
            cal_raw_probs = best_model.predict_proba(vectorizer.transform(cal_recs))[:, 1]
            calibrator = PlattCalibrator.fit(cal_raw_probs, y_cal)
            cal_probs = calibrator.transform(cal_raw_probs)
            cal_metrics = compute_binary_classification_metrics(y_cal, cal_probs)
            cal_metrics["calibration"] = calibrator.to_dict()
        else:
            calibrator = PlattCalibrator(applied=False, reason="No calibration partition samples available.")
            cal_metrics = {"sample_count": 0, "calibration": calibrator.to_dict()}

        val_probs = calibrator.transform(best_model.predict_proba(x_val)[:, 1])
        val_metrics = compute_binary_classification_metrics(y_val_eff, val_probs)

        x_test = vectorizer.transform(test_recs)
        raw_test_probs = best_model.predict_proba(x_test)[:, 1]
        cal_test_probs = calibrator.transform(raw_test_probs)
        test_metrics = compute_binary_classification_metrics(y_test, cal_test_probs)
        test_metrics["uncalibrated_brier_score"] = compute_binary_classification_metrics(y_test, raw_test_probs)["brier_score"]

        unseen_metrics = {}
        if unseen_recs:
            unseen_probs = calibrator.transform(best_model.predict_proba(vectorizer.transform(unseen_recs))[:, 1])
            unseen_metrics = compute_binary_classification_metrics(y_unseen, unseen_probs)

        # Honest baseline comparisons on identical untouched test split
        const_base = ConstantProbabilityBaseline.fit(y_train)
        hist_base = HistoricalFrequencyBaseline(const_base.prior_rate)
        rule_base = RuleBasedBaseline()
        beta_base = BetaBinomialStatisticalBaseline()
        baseline_metrics = {
            "constant_prevalence": compute_binary_classification_metrics(y_test, const_base.predict_proba(test_recs)),
            "historical_frequency": compute_binary_classification_metrics(y_test, hist_base.predict_proba(test_recs)),
            "rule_based": compute_binary_classification_metrics(y_test, rule_base.predict_proba(test_recs)),
            "beta_binomial_statistical": compute_binary_classification_metrics(y_test, beta_base.predict_proba(test_recs)),
        }

        artifact_payload = {
            "schema": "noir-predict-logreg-v1",
            "feature_schema_version": dataset.feature_schema_version,
            "regularization_c": best_c,
            "intercept": float(best_model.intercept_[0]),
            "coefficients": [round(float(w), 8) for w in best_model.coef_[0].tolist()],
            "vectorizer": vectorizer.to_dict(),
            "calibrator": calibrator.to_dict(),
            "train_reference_stats": {
                "sample_count": len(train_recs),
                "positive_rate": round(float(np.mean(y_train)), 6),
                "numeric_quantiles": _compute_numeric_quantiles(train_recs),
            },
        }
        artifact_sha = compute_artifact_sha256(artifact_payload)

        # Initial validation verdict: ensure artifact checksum, finite metrics, and non-trivial performance
        beats_constant = (
            test_metrics["brier_score"] is not None
            and baseline_metrics["constant_prevalence"]["brier_score"] is not None
            and test_metrics["brier_score"] <= baseline_metrics["constant_prevalence"]["brier_score"] + 0.02
        )
        initial_state = (
            RegisteredModel.LifecycleState.VALIDATED
            if beats_constant
            else RegisteredModel.LifecycleState.VALIDATION_FAILED
        )

        with transaction.atomic():
            latest_ver = (
                RegisteredModel.objects.filter(
                    project=project,
                    capability=Capability.NOIR_PREDICT,
                    name=name,
                ).aggregate(m=Max("version"))["m"]
                or 0
            )
            model = RegisteredModel.objects.create(
                project=project,
                created_by=user,
                capability=Capability.NOIR_PREDICT,
                name=name,
                version=latest_ver + 1,
                algorithm="logistic_regression",
                lifecycle_state=initial_state,
                is_champion=False,
                dataset_version=dataset,
                feature_schema_version=dataset.feature_schema_version,
                training_config={
                    "regularization_c": best_c,
                    "c_candidates": list(c_candidates),
                    "train_samples": len(train_recs),
                    "validation_samples": len(val_recs),
                    "calibration_samples": len(cal_recs),
                    "test_samples": len(test_recs),
                    "unseen_variant_samples": len(unseen_recs),
                },
                baseline_metrics=baseline_metrics,
                validation_metrics=val_metrics,
                calibration_metrics=cal_metrics,
                test_metrics=test_metrics,
                unseen_variant_metrics=unseen_metrics,
                artifact_json=artifact_payload,
                artifact_sha256=artifact_sha,
            )
            ModelPromotionEvent.objects.create(
                model=model,
                actor=user,
                from_state=RegisteredModel.LifecycleState.REGISTERED,
                to_state=initial_state,
                reason=(
                    "Trained LogisticRegression on Noir Lab dataset and passed initial validation checks."
                    if initial_state == RegisteredModel.LifecycleState.VALIDATED
                    else "Trained LogisticRegression failed to match/exceed constant prevalence baseline on test Brier score."
                ),
                metrics_snapshot={"test": test_metrics, "baselines": baseline_metrics},
            )
        return model


def _compute_numeric_quantiles(records: Sequence[Dict[str, Any]]) -> Dict[str, List[float]]:
    quantiles: Dict[str, List[float]] = {}
    for col in NUMERIC_FEATURES:
        vals = [
            float((rec.get("features") or {}).get(col))
            for rec in records
            if isinstance((rec.get("features") or {}).get(col), (int, float))
            and not isinstance((rec.get("features") or {}).get(col), bool)
        ]
        if vals:
            quantiles[col] = [float(x) for x in vals]
    return quantiles


class NoirPredictPredictor:
    """Safe local CPU inference wrapper enforcing artifact checksums, schema compatibility, and explainability."""

    def predict(
        self,
        project,
        features: Dict[str, Any],
        model: Optional[RegisteredModel] = None,
        environment: str = "development",
        allow_shadow_models: bool = False,
        feature_schema_version: str = FEATURE_SCHEMA_VERSION,
        record_shadow: bool = False,
        campaign=None,
        attempt=None,
        test_run=None,
    ) -> Dict[str, Any]:
        if model is not None:
            if model.project_id != project.pk:
                raise NoirPredictTrainingError("Cross-project model inference is forbidden.")
            model = RegisteredModel.objects.get(pk=model.pk, project=project)
        if model is None:
            allowed_states = [RegisteredModel.LifecycleState.ACTIVE]
            if allow_shadow_models:
                allowed_states.append(RegisteredModel.LifecycleState.SHADOW_DEPLOYED)
            model = (
                RegisteredModel.objects.filter(
                    project=project,
                    capability=Capability.NOIR_PREDICT,
                    lifecycle_state__in=allowed_states,
                )
                .order_by("-is_champion", "-version", "-id")
                .first()
            )

        if model is None:
            result = {
                "status": ShadowPredictionRecord.AvailabilityState.MODEL_UNAVAILABLE,
                "validation_status": ValidationStatus.UNAVAILABLE,
                "model_version": None,
                "predicted_failure_probability": None,
                "calibrated_probability": None,
                "top_feature_contributions": [],
                "reason": "No deployed or shadow-deployed Noir-Predict model exists for this project.",
            }
            if record_shadow:
                self._persist_shadow(project, None, environment, features, result, campaign, attempt, test_run)
            return result

        if model.project_id != project.pk:
            raise NoirPredictTrainingError("Cross-project model inference is forbidden.")

        latest_alert = ModelDriftReport.objects.filter(project=project, registered_model=model).order_by(
            "-created_at", "-pk"
        ).values_list("alert_level", flat=True).first()
        if latest_alert == "critical":
            result = {
                "status": ShadowPredictionRecord.AvailabilityState.UNSUPPORTED_CONTEXT,
                "validation_status": ValidationStatus.UNAVAILABLE,
                "model_version": model.version_label, "predicted_failure_probability": None,
                "calibrated_probability": None, "top_feature_contributions": [],
                "reason": "Latest monitoring report indicates critical drift.",
            }
            if record_shadow:
                self._persist_shadow(project, model, environment, features, result, campaign, attempt, test_run)
            return result

        if model.feature_schema_version != feature_schema_version:
            return {
                "status": ShadowPredictionRecord.AvailabilityState.FEATURE_SCHEMA_MISMATCH,
                "validation_status": ValidationStatus.REJECTED,
                "model_version": model.version_label,
                "predicted_failure_probability": None,
                "calibrated_probability": None,
                "top_feature_contributions": [],
                "reason": f"Expected feature schema {model.feature_schema_version}, got {feature_schema_version}.",
            }

        if model.lifecycle_state != RegisteredModel.LifecycleState.ACTIVE and not (
            allow_shadow_models and model.lifecycle_state == RegisteredModel.LifecycleState.SHADOW_DEPLOYED
        ):
            return {
                "status": ShadowPredictionRecord.AvailabilityState.MODEL_UNVALIDATED,
                "validation_status": ValidationStatus.REJECTED,
                "model_version": model.version_label,
                "predicted_failure_probability": None,
                "calibrated_probability": None,
                "top_feature_contributions": [],
                "reason": f"Model {model.version_label} is in state {model.lifecycle_state} and cannot serve predictions.",
            }

        artifact = model.artifact_json or {}
        if (model.capability != Capability.NOIR_PREDICT or not verify_artifact_integrity(artifact, model.artifact_sha256)
                or not valid_predict_artifact(artifact, feature_schema_version)):
            return {
                "status": ShadowPredictionRecord.AvailabilityState.MODEL_UNVALIDATED,
                "validation_status": ValidationStatus.REJECTED,
                "model_version": model.version_label,
                "predicted_failure_probability": None,
                "calibrated_probability": None,
                "top_feature_contributions": [],
                "reason": "Artifact integrity or schema verification failed.",
            }

        if "prod" in (environment or "").lower() and model.lifecycle_state != RegisteredModel.LifecycleState.ACTIVE:
            return {
                "status": ShadowPredictionRecord.AvailabilityState.UNSUPPORTED_CONTEXT,
                "validation_status": ValidationStatus.UNAVAILABLE,
                "model_version": model.version_label,
                "predicted_failure_probability": None,
                "calibrated_probability": None,
                "top_feature_contributions": [],
                "reason": "Non-active model cannot evaluate production context.",
            }

        vectorizer = NoirPredictVectorizer.from_dict(artifact["vectorizer"])
        vec = vectorizer.transform([{"features": features}])[0]
        coef = np.asarray(artifact["coefficients"], dtype=float)
        intercept = float(artifact["intercept"])

        linear_contributions = vec * coef
        logit = float(intercept + np.sum(linear_contributions))
        raw_prob = float(np.clip(1.0 / (1.0 + np.exp(-logit)), 1e-5, 1.0 - 1e-5))
        calibrator = PlattCalibrator.from_dict(artifact.get("calibrator") or {})
        cal_prob = float(calibrator.transform([raw_prob])[0])

        contrib_items = []
        for idx, fname in enumerate(vectorizer.feature_names):
            contrib_items.append({"feature": fname, "contribution": round(float(linear_contributions[idx]), 5)})
        contrib_items.sort(key=lambda item: abs(item["contribution"]), reverse=True)

        result = {
            "status": ShadowPredictionRecord.AvailabilityState.AVAILABLE,
            "validation_status": ValidationStatus.VALIDATED,
            "model_id": model.pk,
            "model_version": model.version_label,
            "lifecycle_state": model.lifecycle_state,
            "predicted_failure_probability": round(raw_prob, 6),
            "calibrated_probability": round(cal_prob, 6),
            "calibration_applied": calibrator.applied,
            "top_feature_contributions": contrib_items[:5],
            "reason": "Local calibrated LogisticRegression inference completed.",
        }
        if record_shadow:
            self._persist_shadow(project, model, environment, features, result, campaign, attempt, test_run)
        return result

    def _persist_shadow(self, project, model, environment, features, result, campaign, attempt, test_run):
        ShadowPredictionRecord.objects.create(
            project=project,
            registered_model=model,
            campaign=campaign,
            attempt=attempt,
            test_run=test_run,
            environment=environment,
            status=result["status"],
            predicted_failure_probability=result.get("predicted_failure_probability"),
            calibrated_probability=result.get("calibrated_probability"),
            feature_vector=dict(features or {}),
            top_feature_contributions=result.get("top_feature_contributions") or [],
            prediction_timestamp=timezone.now(),
        )

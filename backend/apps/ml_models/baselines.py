"""Baseline failure predictors and unified binary classification evaluation metrics."""

from typing import Any, Dict, List, Optional, Sequence

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 5) -> Optional[float]:
    if len(y_true) == 0:
        return None
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for idx in range(n_bins):
        lo, hi = bins[idx], bins[idx + 1]
        if idx == n_bins - 1:
            mask = (y_prob >= lo) & (y_prob <= hi)
        else:
            mask = (y_prob >= lo) & (y_prob < hi)
        count = int(np.sum(mask))
        if count > 0:
            acc = float(np.mean(y_true[mask]))
            conf = float(np.mean(y_prob[mask]))
            ece += (count / n) * abs(acc - conf)
    return round(float(ece), 6)


def compute_binary_classification_metrics(
    y_true: Sequence[int],
    y_prob: Sequence[float],
    threshold: float = 0.5,
) -> Dict[str, Any]:
    y_arr = np.asarray(y_true, dtype=int)
    p_arr = np.clip(np.asarray(y_prob, dtype=float), 1e-6, 1.0 - 1e-6)
    n = int(len(y_arr))
    if n == 0:
        return {
            "sample_count": 0,
            "positive_count": 0,
            "prevalence": None,
            "accuracy": None,
            "precision": None,
            "recall": None,
            "f1": None,
            "roc_auc": None,
            "pr_auc": None,
            "brier_score": None,
            "log_loss": None,
            "ece": None,
        }

    preds = (p_arr >= threshold).astype(int)
    pos = int(np.sum(y_arr))
    has_both_classes = len(np.unique(y_arr)) == 2
    roc_auc = round(float(roc_auc_score(y_arr, p_arr)), 6) if has_both_classes else None
    pr_auc = round(float(average_precision_score(y_arr, p_arr)), 6) if has_both_classes else None

    return {
        "sample_count": n,
        "positive_count": pos,
        "prevalence": round(pos / n, 6),
        "accuracy": round(float(accuracy_score(y_arr, preds)), 6),
        "precision": round(float(precision_score(y_arr, preds, zero_division=0)), 6),
        "recall": round(float(recall_score(y_arr, preds, zero_division=0)), 6),
        "f1": round(float(f1_score(y_arr, preds, zero_division=0)), 6),
        "roc_auc": roc_auc,
        "pr_auc": pr_auc,
        "brier_score": round(float(brier_score_loss(y_arr, p_arr)), 6),
        "log_loss": round(float(log_loss(y_arr, p_arr, labels=[0, 1])), 6),
        "ece": compute_ece(y_arr, p_arr),
    }


class ConstantProbabilityBaseline:
    """Predicts training failure prevalence."""

    def __init__(self, prior_rate: float):
        self.prior_rate = float(np.clip(prior_rate, 0.01, 0.99))

    @classmethod
    def fit(cls, y_train: Sequence[int]) -> "ConstantProbabilityBaseline":
        if len(y_train) == 0:
            return cls(0.5)
        return cls(float(np.mean(y_train)))

    def predict_proba(self, records: Sequence[Dict[str, Any]]) -> List[float]:
        return [self.prior_rate for _ in records]


class HistoricalFrequencyBaseline:
    """Predicts smoothed historical failure frequency observed strictly prior to each attempt."""

    def __init__(self, global_prior: float, pseudo_count: float = 2.0):
        self.global_prior = float(np.clip(global_prior, 0.01, 0.99))
        self.pseudo_count = float(pseudo_count)

    def predict_proba(self, records: Sequence[Dict[str, Any]]) -> List[float]:
        probs = []
        for rec in records:
            feats = rec.get("features") or {}
            prior_n = float(feats.get("prior_comparable_outcomes_count") or feats.get("prior_attempts_count") or 0.0)
            prior_rate = feats.get("recent_failure_frequency")
            if prior_rate is None:
                prior_rate = feats.get("recent_failure_rate")
            if prior_rate is None or prior_n <= 0:
                probs.append(self.global_prior)
            else:
                failures = float(prior_rate) * prior_n
                p = (failures + self.pseudo_count * self.global_prior) / (prior_n + self.pseudo_count)
                probs.append(float(np.clip(p, 0.01, 0.99)))
        return probs


class RuleBasedBaseline:
    """Simple deterministic risk score using observed errors, timeouts, and latency degradation."""

    def predict_proba(self, records: Sequence[Dict[str, Any]]) -> List[float]:
        probs = []
        for rec in records:
            feats = rec.get("features") or {}
            score = 0.08
            err = float(feats.get("current_error_rate_percent") or 0.0)
            timeouts = float(feats.get("current_timeout_count") or 0.0)
            prior_rate = float(feats.get("recent_failure_frequency") or feats.get("recent_failure_rate") or 0.0)
            lat = float(feats.get("current_mean_latency_ms") or 0.0)
            if err > 0.0:
                score += min(0.55, err / 100.0)
            if timeouts > 0.0:
                score += min(0.20, timeouts * 0.05)
            if prior_rate > 0.0:
                score += 0.25 * prior_rate
            if lat > 150.0:
                score += 0.10
            probs.append(float(np.clip(score, 0.01, 0.99)))
        return probs


class BetaBinomialStatisticalBaseline:
    """Beta-Binomial posterior mean predictor from prior comparable attempts."""

    def __init__(self, alpha0: float = 1.0, beta0: float = 3.0):
        self.alpha0 = alpha0
        self.beta0 = beta0

    def predict_proba(self, records: Sequence[Dict[str, Any]]) -> List[float]:
        probs = []
        for rec in records:
            feats = rec.get("features") or {}
            prior_n = float(feats.get("prior_comparable_outcomes_count") or feats.get("prior_attempts_count") or 0.0)
            prior_rate = float(feats.get("recent_failure_frequency") or feats.get("recent_failure_rate") or 0.0)
            k = prior_n * prior_rate
            p = (self.alpha0 + k) / (self.alpha0 + self.beta0 + prior_n)
            probs.append(float(np.clip(p, 0.01, 0.99)))
        return probs

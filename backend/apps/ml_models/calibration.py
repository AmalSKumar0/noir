"""Post-hoc probability calibration (Platt logistic scaling) fitted strictly on calibration partition."""

from dataclasses import dataclass
from typing import Any, Dict, Sequence

import numpy as np
from sklearn.linear_model import LogisticRegression


def _logit(probs: np.ndarray) -> np.ndarray:
    clipped = np.clip(probs, 1e-5, 1.0 - 1e-5)
    return np.log(clipped / (1.0 - clipped))


@dataclass
class PlattCalibrator:
    applied: bool
    coef: float = 1.0
    intercept: float = 0.0
    reason: str = ""

    @classmethod
    def fit(cls, raw_probs: Sequence[float], y_cal: Sequence[int]) -> "PlattCalibrator":
        y_arr = np.asarray(y_cal, dtype=int)
        p_arr = np.asarray(raw_probs, dtype=float)
        if len(y_arr) < 4 or len(np.unique(y_arr)) < 2:
            return cls(
                applied=False,
                coef=1.0,
                intercept=0.0,
                reason="Calibration split has fewer than 4 samples or a single label class; identity mapping preserved.",
            )
        logits = _logit(p_arr).reshape(-1, 1)
        lr = LogisticRegression(C=1.0, max_iter=500, random_state=42)
        lr.fit(logits, y_arr)
        return cls(
            applied=True,
            coef=float(lr.coef_[0][0]),
            intercept=float(lr.intercept_[0]),
            reason="Platt logistic scaling fitted on held-out calibration split.",
        )

    def transform(self, raw_probs: Sequence[float]) -> np.ndarray:
        p_arr = np.asarray(raw_probs, dtype=float)
        if not self.applied:
            return np.clip(p_arr, 1e-5, 1.0 - 1e-5)
        z = self.coef * _logit(p_arr) + self.intercept
        return np.clip(1.0 / (1.0 + np.exp(-z)), 1e-5, 1.0 - 1e-5)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "applied": self.applied,
            "coef": self.coef,
            "intercept": self.intercept,
            "reason": self.reason,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PlattCalibrator":
        return cls(
            applied=bool(data.get("applied", False)),
            coef=float(data.get("coef", 1.0)),
            intercept=float(data.get("intercept", 0.0)),
            reason=str(data.get("reason") or ""),
        )

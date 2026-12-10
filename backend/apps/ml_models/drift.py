"""Phase 12 Data Drift Detection: Population Stability Index (PSI) and Kolmogorov-Smirnov (KS) checks."""

import math
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np


def compute_psi(expected: Sequence[float], actual: Sequence[float], bins: int = 8) -> float:
    exp = np.asarray(expected, dtype=float)
    act = np.asarray(actual, dtype=float)
    if len(exp) < 4 or len(act) < 4:
        return 0.0
    quantiles = np.linspace(0.0, 100.0, bins + 1)
    edges = np.unique(np.percentile(exp, quantiles))
    if len(edges) < 2:
        return 0.0
    edges[0] = -np.inf
    edges[-1] = np.inf
    exp_counts, _ = np.histogram(exp, bins=edges)
    act_counts, _ = np.histogram(act, bins=edges)

    exp_pct = np.clip(exp_counts / max(1, len(exp)), 1e-4, 1.0)
    act_pct = np.clip(act_counts / max(1, len(act)), 1e-4, 1.0)
    psi = float(np.sum((act_pct - exp_pct) * np.log(act_pct / exp_pct)))
    return round(max(0.0, psi), 6)


def compute_ks_test(sample_a: Sequence[float], sample_b: Sequence[float]) -> Tuple[float, float]:
    """Two-sample Kolmogorov-Smirnov statistic and asymptotic p-value."""
    a = np.sort(np.asarray(sample_a, dtype=float))
    b = np.sort(np.asarray(sample_b, dtype=float))
    n1, n2 = len(a), len(b)
    if n1 == 0 or n2 == 0:
        return 0.0, 1.0
    all_vals = np.concatenate([a, b])
    cdf_a = np.searchsorted(a, all_vals, side="right") / n1
    cdf_b = np.searchsorted(b, all_vals, side="right") / n2
    d_stat = float(np.max(np.abs(cdf_a - cdf_b)))
    en = math.sqrt((n1 * n2) / (n1 + n2))
    lam = (en + 0.12 + 0.11 / max(en, 1e-9)) * d_stat
    # Smirnov asymptotic series
    p_val = 0.0
    for k in range(1, 20):
        p_val += 2.0 * ((-1.0) ** (k - 1)) * math.exp(-2.0 * (k * k) * (lam * lam))
    p_val = min(1.0, max(0.0, p_val)) if lam > 0.0 else 1.0
    return round(d_stat, 6), round(p_val, 6)

"""Safe structured JSON artifact serialization and SHA-256 verification (no untrusted pickle)."""

import hashlib
import json
import math
from typing import Any, Dict, List

import numpy as np


def compute_artifact_sha256(payload: Dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def verify_artifact_integrity(payload: Dict[str, Any], expected_sha256: str) -> bool:
    if not isinstance(payload, dict) or not expected_sha256:
        return False
    try:
        return compute_artifact_sha256(payload) == expected_sha256
    except (ValueError, TypeError, OverflowError, RecursionError):
        return False


def finite_number(value):
    return type(value) in (float, int) and abs(value) <= 1.7976931348623157e308


def valid_scaler(scaler, keys):
    if not isinstance(scaler, dict):
        return False
    for name in ("means", "medians", "stds"):
        values = scaler.get(name)
        if not isinstance(values, dict) or set(values) != set(keys):
            return False
        if not all(finite_number(v) and (name != "stds" or v > 0) for v in values.values()):
            return False
    return True


def valid_forest(artifact, keys):
    if artifact.get("schema") != "noir-detect-iforest-v1" or artifact.get("feature_names") != list(keys):
        return False
    if not valid_scaler(artifact.get("scaler"), keys):
        return False
    threshold = artifact.get("anomaly_threshold_score")
    maximum = artifact.get("max_samples")
    if not finite_number(threshold) or not 0 < threshold <= 1 or type(maximum) is not int or not 2 <= maximum <= 128:
        return False
    trees = artifact.get("trees")
    if not isinstance(trees, list) or not 1 <= len(trees) <= 256:
        return False
    for tree in trees:
        fields = ("feature", "children_left", "children_right", "threshold", "n_node_samples")
        if not isinstance(tree, dict) or any(not isinstance(tree.get(k), list) for k in fields):
            return False
        n = len(tree["feature"])
        if not 1 <= n <= 2 * maximum - 1 or any(len(tree[k]) != n for k in fields):
            return False
        for node, (feature, left, right, split, count) in enumerate(zip(*(tree[k] for k in fields))):
            if any(type(v) is not int for v in (feature, left, right, count)) or not finite_number(split):
                return False
            if not 1 <= count <= maximum:
                return False
            if (left, right) != (-1, -1) and not (
                node < left < n and node < right < n and left != right and 0 <= feature < len(keys)
            ):
                return False
    return True


def _euler_gamma_c(n: int) -> float:
    """Average path length of unsuccessful search in BST (Liu et al., 2008)."""
    if n <= 1:
        return 0.0
    if n == 2:
        return 1.0
    return 2.0 * (math.log(n - 1.0) + 0.5772156649) - (2.0 * (n - 1.0) / n)


def export_isolation_forest_json(model, feature_names: List[str], scaler_meta: Dict[str, Any], threshold_score: float) -> Dict[str, Any]:
    """Export fitted scikit-learn IsolationForest trees cleanly into JSON without pickle."""
    trees = []
    for est in model.estimators_:
        tr = est.tree_
        trees.append({
            "feature": tr.feature.tolist(),
            "children_left": tr.children_left.tolist(),
            "children_right": tr.children_right.tolist(),
            "threshold": [round(float(x), 8) for x in tr.threshold.tolist()],
            "n_node_samples": tr.n_node_samples.tolist(),
        })
    return {
        "schema": "noir-detect-iforest-v1",
        "feature_names": list(feature_names),
        "scaler": scaler_meta,
        "max_samples": int(model._max_samples),
        "offset": float(model.offset_),
        "anomaly_threshold_score": float(threshold_score),
        "trees": trees,
    }


def score_isolation_forest_json(artifact: Dict[str, Any], x_scaled: np.ndarray) -> np.ndarray:
    """Compute IsolationForest anomaly score (= -score_samples, higher = more anomalous) from JSON trees."""
    max_samples = max(2, int(artifact.get("max_samples") or 256))
    c_n = _euler_gamma_c(max_samples)
    trees = artifact.get("trees") or []
    if not trees:
        raise ValueError("IsolationForest artifact contains zero trees.")

    n_rows = x_scaled.shape[0]
    depths_sum = np.zeros(n_rows, dtype=float)
    for tree in trees:
        feats = tree["feature"]
        left = tree["children_left"]
        right = tree["children_right"]
        thresh = tree["threshold"]
        node_samples = tree["n_node_samples"]
        for row_idx in range(n_rows):
            node = 0
            depth = 0.0
            while left[node] != -1:
                f_idx = feats[node]
                if x_scaled[row_idx, f_idx] <= thresh[node]:
                    node = left[node]
                else:
                    node = right[node]
                depth += 1.0
            depths_sum[row_idx] += depth + _euler_gamma_c(int(node_samples[node]))

    avg_depth = depths_sum / len(trees)
    # Match sklearn's -score_samples(X) = 2^(-E(h(x))/c(n)) -> range (0, 1], higher = more anomalous
    anomaly_severity_raw = np.power(2.0, -avg_depth / max(c_n, 1e-9))
    return anomaly_severity_raw

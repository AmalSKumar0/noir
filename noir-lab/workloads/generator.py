"""Configurable, seeded workload generator measuring actual HTTP latencies and errors."""

import json
import random
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List


def run_workload(
    base_url: str,
    endpoint: str = "/external",
    method: str = "GET",
    profile: str = "steady",
    requests_count: int = 8,
    concurrency: int = 1,
    seed: int = 42,
    timeout_sec: float = 1.5,
) -> Dict[str, Any]:
    """Execute bounded traffic against a Noir Lab instance and return actual observed measurements."""
    rng = random.Random(seed)
    target_url = base_url.rstrip("/") + "/" + endpoint.lstrip("/")
    latencies_ms: List[float] = []
    successes = 0
    failures = 0
    timeouts = 0
    status_codes: Dict[int, int] = {}

    def _one(idx: int) -> Dict[str, Any]:
        if profile == "bursty" and idx % 4 == 0:
            time.sleep(0.01 * rng.random())
        data = json.dumps({"product_id": 1, "qty": 1}).encode("utf-8") if method == "POST" else None
        req = urllib.request.Request(target_url, data=data, method=method)
        if data is not None:
            req.add_header("Content-Type", "application/json")
        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                _ = resp.read()
                dt = round((time.perf_counter() - t0) * 1000.0, 3)
                return {"ok": 200 <= resp.status < 400, "code": resp.status, "latency_ms": dt, "timeout": False}
        except urllib.error.HTTPError as herr:
            dt = round((time.perf_counter() - t0) * 1000.0, 3)
            return {"ok": False, "code": herr.code, "latency_ms": dt, "timeout": herr.code == 504}
        except Exception as exc:
            dt = round((time.perf_counter() - t0) * 1000.0, 3)
            is_to = "timed out" in str(exc).lower()
            return {"ok": False, "code": 0, "latency_ms": dt, "timeout": is_to}

    t_start = time.perf_counter()
    workers = max(1, min(concurrency, 8))
    if workers == 1:
        results = [_one(i) for i in range(requests_count)]
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(_one, range(requests_count)))
    wall_s = max(0.001, time.perf_counter() - t_start)

    for r in results:
        latencies_ms.append(r["latency_ms"])
        code = int(r["code"])
        status_codes[code] = status_codes.get(code, 0) + 1
        if r["ok"]:
            successes += 1
        else:
            failures += 1
        if r["timeout"]:
            timeouts += 1

    # Query /metrics from lab app if available
    app_metrics = {}
    try:
        with urllib.request.urlopen(base_url.rstrip("/") + "/metrics", timeout=1.0) as mresp:
            app_metrics = json.loads(mresp.read().decode("utf-8"))
    except Exception:
        app_metrics = {}

    return {
        "profile": profile,
        "seed": seed,
        "requests_count": len(results),
        "successful_count": successes,
        "failed_count": failures,
        "timeout_count": timeouts,
        "error_rate_percent": round((failures / len(results)) * 100.0, 2) if results else None,
        "throughput_rps": round(len(results) / wall_s, 2),
        "latencies_ms": latencies_ms,
        "mean_latency_ms": round(sum(latencies_ms) / len(latencies_ms), 3) if latencies_ms else None,
        "status_codes": status_codes,
        "app_metrics": app_metrics,
    }

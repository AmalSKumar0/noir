"""Find a repeatable latency boundary in the in-process Noir Lab shop fixture."""

import argparse
import json
import math
from contextlib import closing

from applications.shop_service import LabApplicationState, VARIANT_DEFINITIONS


def run_campaign(variant="healthy_v1", limit_ms=60, workers=1, max_delay_ms=240, seed=42):
    """Search on a 10 ms injection grid. Each trial starts with fresh fixture state."""
    for value, low, high, name in (
        (limit_ms, 1, 500, "limit_ms"),
        (workers, 0, 4, "workers"),
        (max_delay_ms, 10, 400, "max_delay_ms"),
    ):
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"{name} must be an integer between {low} and {high}")
    if max_delay_ms % 10:
        raise ValueError("max_delay_ms must be a multiple of 10")

    report = {
        "variant": variant, "limit_ms": limit_ms, "workers": workers,
        "max_delay_ms": max_delay_ms, "seed": seed, "steps": [],
    }

    def probe(app, cpu):
        response = app._simulate_dependency("db", simulated_workers=cpu)
        return {key: response[key] for key in ("status", "latency_ms")}

    def passes(sample):
        return sample["status"] == 200 and sample["latency_ms"] <= limit_ms

    def measure(delay, cpu, reason):
        step = {"delay_ms": delay, "workers": cpu, "reason": reason, "trials": []}
        report["steps"].append(step)
        verdicts = []
        for trial in range(2):
            with closing(LabApplicationState(variant, seed + trial)) as app:
                baseline = probe(app, 0)
                record = {"baseline": baseline}
                step["trials"].append(record)
                if not passes(baseline):
                    report["outcome"] = "baseline_failed"
                    return None
                try:
                    if delay:
                        app.apply_fault("network_delay", {"latency_ms": delay})
                    # Probe after the first fault, then keep it active during the CPU delay.
                    record["delay_only"] = probe(app, 0)
                    record["combined"] = probe(app, cpu)
                finally:
                    app.clear_fault()
                record["recovery"] = probe(app, 0)
                if not passes(record["recovery"]):
                    report["outcome"] = "recovery_failed"
                    return None
                verdicts.append(passes(record["combined"]))
        if verdicts[0] != verdicts[1]:
            report["outcome"] = "inconclusive"
            return None
        step["passed"] = verdicts[0]
        return step

    low = measure(0, workers, "fixed CPU control")
    if low is None:
        return report
    if not low["passed"]:
        report.update(outcome="control_failed", lowest_failing_delay_ms=0)
        return report
    high = measure(max_delay_ms, workers, "upper bound")
    if high is None:
        return report
    if high["passed"]:
        report.update(outcome="no_failure_observed", highest_passing_delay_ms=max_delay_ms)
        return report

    while high["delay_ms"] - low["delay_ms"] > 10:
        # Fit a local line through measured endpoints to predict the first breach.
        def latency(step):
            return sum(row["combined"]["latency_ms"] for row in step["trials"]) / 2

        left, right = low["delay_ms"] // 10, high["delay_ms"] // 10
        slope = (latency(high) - latency(low)) / (right - left)
        if slope > 0 and all(row["combined"]["status"] == 200 for row in high["trials"]):
            candidate = left + math.floor((limit_ms - latency(low)) / slope) + 1
            reason = "linear latency prediction"
        else:
            candidate = (left + right) // 2
            reason = "interval midpoint"
        candidate = max(left + 1, min(right - 1, candidate))
        result = measure(candidate * 10, workers, reason)
        if result is None:
            return report
        if result["passed"]:
            low = result
        else:
            high = result

    # Match request order and seeds to test whether the delay alone explains failure.
    control = measure(high["delay_ms"], 0, "delay-only control at failing setting")
    if control is None:
        return report
    report.update(
        outcome="boundary_found",
        highest_passing_delay_ms=low["delay_ms"],
        lowest_failing_delay_ms=high["delay_ms"],
        requires_combination_in_trials=bool(workers and control["passed"]),
    )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", choices=sorted(VARIANT_DEFINITIONS), default="healthy_v1")
    parser.add_argument("--limit-ms", type=int, default=60)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--max-delay-ms", type=int, default=240)
    parser.add_argument("--seed", type=int, default=42)
    try:
        print(json.dumps(run_campaign(**vars(parser.parse_args())), indent=2))
    except ValueError as error:
        parser.error(str(error))

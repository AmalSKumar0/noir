"""Explainable, deterministic local reporting for decisions, PR selection, and flaky history."""

from typing import Any, Dict, List, Optional, Sequence

from .contracts import (
    DecisionAction,
    DecisionExplanation,
    EngineMode,
    ExecutionObservation,
    ModelAvailabilityStatus,
    PolicyEvaluationResult,
)
from .redaction import redact_sensitive


def build_decision_explanation(
    observation: ExecutionObservation,
    policy_result: PolicyEvaluationResult,
    model_status: ModelAvailabilityStatus,
    attempt_rows: Sequence[Dict[str, Any]],
    approved_snapshot: Optional[Dict[str, Any]] = None,
) -> DecisionExplanation:
    """Build a structured, evidence-backed explanation strictly separating facts from hypotheses."""
    snapshot = approved_snapshot or {}
    content = snapshot.get("content") or {}
    mapping = snapshot.get("mapping") or {}

    assertion_text = redact_sensitive(content.get("assertion") or observation.expected_behavior or "Approved regression assertion", 500)
    fixture_name = redact_sensitive(mapping.get("fixture") or "approved_fixture", 120)
    field_name = redact_sensitive(mapping.get("field") or "", 120)
    expected_val = redact_sensitive(mapping.get("expected") if "expected" in mapping else observation.expected_behavior, 250)

    what_was_tested = (
        f"Approved test '{observation.test_id}' (draft revision {observation.test_revision}) "
        f"checking fixture '{fixture_name}'"
        + (f" field '{field_name}' == {expected_val}" if field_name else "")
        + f" on commit {observation.commit_sha[:12]} in environment '{observation.environment or 'unspecified'}'."
    )

    run_ids = [int(item["run_id"]) for item in attempt_rows if item.get("run_id") is not None]
    if observation.run_id is not None and observation.run_id not in run_ids:
        run_ids.append(int(observation.run_id))

    prior_outcomes = [f"attempt {item.get('run__attempt')}: {item.get('run__status')}" for item in attempt_rows]
    observed_summary = redact_sensitive(observation.observed_behavior or "No runner output captured.", 600)
    what_was_observed = (
        f"Attempt {observation.attempt_number} of {observation.approved_budget} finished with outcome "
        f"'{observation.execution_outcome}' in {observation.execution_duration_ms if observation.execution_duration_ms is not None else 'unknown'} ms. "
        f"Output: {observed_summary}"
    )

    observed_facts: List[str] = [
        f"Executed approved test '{observation.test_id}' (revision {observation.test_revision}).",
        f"Attempt {observation.attempt_number} of {observation.approved_budget} produced outcome '{observation.execution_outcome}'.",
        f"Recorded assertion expectation: {assertion_text}.",
        f"Observed output summary: {observed_summary}",
    ]
    if prior_outcomes:
        observed_facts.append(f"Recorded attempt sequence in series: {', '.join(prior_outcomes)}.")
    if observation.dirty:
        observed_facts.append("Git working tree was modified (dirty=True) during execution.")
    if observation.available_telemetry.collection_status == "unavailable":
        observed_facts.append(
            "Runtime probe telemetry (latency, availability, CPU, memory) was not collected for this pytest run."
        )

    suspected_causes: List[str] = []
    if policy_result.decision == DecisionAction.STOP_FAILURE:
        suspected_causes.append(
            "Observed fixture output differed from the approved expected value. "
            "Evidence is insufficient to isolate application code vs environment state as the root cause."
        )
    elif policy_result.decision == DecisionAction.STOP_EXECUTION_ERROR:
        suspected_causes.append(
            "Runner, pytest fixture, or test environment failed before completing the assertion. "
            "Service behavior could not be evaluated on this attempt."
        )
    elif policy_result.decision == DecisionAction.STOP_UNSAFE:
        suspected_causes.append(
            "Execution was halted by a deterministic safety or approval boundary; no root-cause inference was performed."
        )
    elif policy_result.decision == DecisionAction.STOP_CANCELLED:
        suspected_causes.append("Execution was stopped due to an explicit cancellation request.")

    uncertainties: List[str] = [
        "No trained and validated ML prediction model is available in Phase 7; decisions use deterministic local policies.",
    ]
    if policy_result.decision in (DecisionAction.CONTINUE, DecisionAction.STOP_BUDGET_EXHAUSTED):
        uncertainties.append(
            "Passing regression attempts do not establish overall service reliability or prove absence of intermittent faults."
        )
    if observation.dirty:
        uncertainties.append("Working tree had uncommitted modifications; results may not reproduce cleanly on a clean commit.")
    if observation.available_telemetry.unavailable_fields:
        uncertainties.append(
            "Unavailable telemetry fields: " + ", ".join(observation.available_telemetry.unavailable_fields) + "."
        )

    if policy_result.decision == DecisionAction.CONTINUE:
        next_check = (
            f"Proceed deterministically to attempt {observation.attempt_number + 1} of "
            f"{observation.approved_budget} under the same approved test digest."
        )
    elif policy_result.decision == DecisionAction.STOP_FAILURE:
        next_check = (
            f"Inspect fixture '{fixture_name}' and target service logs for run #{observation.run_id or 'latest'} "
            "to determine why the observed value diverged from the approved expectation."
        )
    elif policy_result.decision == DecisionAction.STOP_EXECUTION_ERROR:
        next_check = (
            "Verify pytest fixture setup, container/service availability, and runner dependencies before re-running."
        )
    elif policy_result.decision == DecisionAction.STOP_CANCELLED:
        next_check = "Confirm cancellation cleanup and re-run manually when the workspace is ready."
    elif policy_result.decision == DecisionAction.STOP_UNSAFE:
        next_check = "Resolve the safety, approval, or budget bound violation before scheduling another run."
    else:
        next_check = (
            f"Fixed budget of {observation.approved_budget} attempts completed. Review run history and telemetry "
            "or run a targeted fault experiment if further reliability evidence is needed."
        )

    evidence_references = [f"run:{rid}" for rid in run_ids]
    evidence_references.append(f"approval:draft_revision:{observation.test_revision}")
    if observation.experiment_id is not None:
        evidence_references.append(f"fault:{observation.experiment_id}")
    if observation.requirement_id is not None:
        evidence_references.append(f"requirement:{observation.requirement_id}")

    return DecisionExplanation(
        what_was_tested=what_was_tested,
        what_was_observed=what_was_observed,
        decision=policy_result.decision,
        decision_reason=policy_result.decision_reason,
        triggered_policy=f"{policy_result.triggered_policy} ({policy_result.policy_rule_id})",
        attempts_executed=observation.attempt_number,
        attempts_remaining=observation.remaining_budget,
        supporting_run_ids=run_ids,
        evidence_references=evidence_references,
        observed_facts=observed_facts,
        suspected_causes=suspected_causes,
        uncertainties=uncertainties,
        next_check=next_check,
        engine_mode=EngineMode.DETERMINISTIC_LOCAL,
        model_available=model_status.available,
    )


def build_legacy_compatible_fields(explanation: DecisionExplanation) -> Dict[str, Any]:
    """Provide backward-compatible insight summary keys derived strictly from DecisionExplanation."""
    return {
        "decision": explanation.decision,
        "observation": explanation.what_was_observed,
        "possible_cause": (
            explanation.suspected_causes[0]
            if explanation.suspected_causes
            else "No failure observed; root-cause analysis not required."
        ),
        "uncertainty": " ".join(explanation.uncertainties),
        "next_check": explanation.next_check,
        "run_ids": list(explanation.supporting_run_ids),
    }


def build_pr_selection_explanation(
    selected_count: int,
    full_suite_required: bool,
    unmatched_paths: Sequence[str],
    recent_failure_count: int,
) -> str:
    """Deterministic, evidence-backed explanation for PR test selection."""
    base = (
        f"Selected {selected_count} historically observed test{'s' if selected_count != 1 else ''} "
        "from explicit noir.test-map.json path mappings"
    )
    if recent_failure_count > 0:
        base += f", prioritizing tests with recent environment failures ({recent_failure_count} failure record(s) matched)."
    else:
        base += ", ordered deterministically by name (no recent environment failures recorded)."

    if full_suite_required:
        if unmatched_paths:
            preview = ", ".join(unmatched_paths[:10])
            base += f" Full suite required because no path mapping covers: {preview}."
        else:
            base += " Full suite required because no mapped tests matched the changed files."
    return base[:1000]


def build_failure_group_summary(evidence: Sequence[Dict[str, Any]], test_id: str = "") -> Dict[str, Any]:
    """Deterministic summary of grouped failure messages citing observed counts and run IDs."""
    if not evidence:
        return {
            "summary": "No failed runs were found for the selected revision and environment.",
            "runs": [],
            "engine_mode": EngineMode.DETERMINISTIC_LOCAL,
        }

    total_failures = sum(int(item.get("samples") or 0) for item in evidence)
    top = evidence[0]
    top_msg = redact_sensitive(top.get("message") or "No failure message recorded", 300)
    run_ids = [int(item["run"]) for item in evidence if item.get("run") is not None]
    subject = f" for '{redact_sensitive(test_id, 180)}'" if test_id else ""

    summary = (
        f"Observed {total_failures} failure sample(s) across {len(evidence)} distinct message group(s){subject}. "
        f"Most frequent failure ({top.get('samples', 0)} sample(s), run #{top.get('run')}): \"{top_msg}\". "
        "Note: this deterministic summary reflects observed failure messages only and does not diagnose root cause."
    )
    return {
        "summary": summary[:1500],
        "runs": run_ids,
        "engine_mode": EngineMode.DETERMINISTIC_LOCAL,
    }

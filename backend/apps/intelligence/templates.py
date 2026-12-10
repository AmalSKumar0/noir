"""Deterministic, template-based generation for regression drafts, requirements, and experiments."""

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .redaction import redact_sensitive


class TemplateInputRequired(Exception):
    """Raised when deterministic templates cannot represent the input without developer clarification."""

    def __init__(self, code: str, detail: str, supported_templates: Optional[List[str]] = None):
        super().__init__(detail)
        self.code = code
        self.detail = detail
        self.supported_templates = supported_templates or []


FAULT_TEMPLATES: Dict[str, Dict[str, str]] = {
    "container_stop": {
        "setup": "Ensure target service container is running in steady state and health check fixture is ready.",
        "action": "Inject container_stop fault with approved parameters ({params}) and wait for recovery.",
        "assertion_prefix": "Verify service meets expected behavior after container stop",
        "question": "Confirm the pytest fixture name and steady-state probe field used to observe container recovery.",
    },
    "container_restart": {
        "setup": "Ensure target service container is healthy before triggering a controlled restart.",
        "action": "Inject container_restart fault with approved parameters ({params}) and observe request handling.",
        "assertion_prefix": "Verify service meets expected behavior after container restart",
        "question": "Confirm which endpoint or fixture field verifies post-restart state integrity.",
    },
    "network_delay": {
        "setup": "Configure the service dependency and client timeout/fallback fixture in baseline state.",
        "action": "Inject network_delay fault with approved parameters ({params}) and execute the target operation.",
        "assertion_prefix": "Verify service satisfies expected delay/fallback behavior",
        "question": "Confirm the observed response field and timeout threshold enforced by the fixture.",
    },
    "network_loss": {
        "setup": "Ensure client retry/fallback path and baseline target service are active.",
        "action": "Inject network_loss fault with approved parameters ({params}) and send test requests.",
        "assertion_prefix": "Verify service satisfies expected packet-loss resilience behavior",
        "question": "Confirm retry/availability bounds and the dictionary field returned by the fixture.",
    },
    "cpu_stress": {
        "setup": "Verify service worker pool and baseline latency before applying CPU contention.",
        "action": "Inject cpu_stress fault with approved parameters ({params}) and exercise the endpoint.",
        "assertion_prefix": "Verify service satisfies expected degraded-throughput behavior under CPU stress",
        "question": "Confirm whether the fixture measures status code, fallback mode, or latency bounds.",
    },
    "memory_stress": {
        "setup": "Ensure container memory limits and baseline service health are verified.",
        "action": "Inject memory_stress fault with approved parameters ({params}) and invoke the target path.",
        "assertion_prefix": "Verify service avoids OOM termination and preserves expected behavior",
        "question": "Confirm post-rollback memory/health field exposed by the pytest fixture.",
    },
}


SUPPORTED_REQUIREMENT_TEMPLATES: List[Dict[str, Any]] = [
    {
        "name": "retry_policy",
        "keywords": ("retry", "retries", "re-try", "backoff", "attempt"),
        "questions": [
            ("error_condition", ("timeout", "5xx", "500", "502", "503", "504", "network", "connection"),
             "Which specific error or failure condition triggers a retry?"),
            ("retry_count", ("once", "twice", "two", "three", "times", "1", "2", "3", "4", "5"),
             "How many retry attempts are permitted before stopping?"),
        ],
    },
    {
        "name": "timeout_fallback",
        "keywords": ("timeout", "timed out", "fallback", "cache", "cached", "degrade", "stale"),
        "questions": [
            ("timeout_threshold", ("ms", "millisecond", "second", "sec", "timeout"),
             "What timeout threshold triggers the fallback or cached path?"),
            ("fallback_source", ("cache", "cached", "default", "fallback", "stale"),
             "What exact fallback value or source must be returned?"),
        ],
    },
    {
        "name": "outcome_display",
        "keywords": ("show", "display", "render", "report", "return", "status", "outcome", "message"),
        "questions": [
            ("expected_output", ("json", "status", "error", "cached", "value", "outcome", "code"),
             "What exact observable output, field, or status must be verified?"),
        ],
    },
    {
        "name": "error_rejection",
        "keywords": ("reject", "deny", "block", "400", "401", "403", "404", "429", "invalid", "error", "fail"),
        "questions": [
            ("terminal_outcome", ("400", "401", "403", "404", "429", "500", "503", "exception", "error"),
             "What exact status code or error response must be returned on failure?"),
        ],
    },
    {
        "name": "recovery_health",
        "keywords": ("recover", "recovery", "restart", "rto", "availability", "healthy", "reconnect"),
        "questions": [
            ("recovery_bound", ("rto", "second", "ms", "within"),
             "What maximum recovery time or availability target applies?"),
        ],
    },
]


def _format_fault_params(evidence: Dict[str, Any]) -> str:
    params = [
        f"{key.removeprefix('parameters.')}={val}"
        for key, val in sorted(evidence.items())
        if key.startswith("parameters.")
    ]
    return ", ".join(params) if params else "default approved parameters"


def generate_fault_criterion_draft(evidence: Dict[str, Any], expected_ref: str) -> Dict[str, Any]:
    """Generate a deterministic, template-backed regression draft from a failed fault criterion."""
    fault_type = str(evidence.get("fault_type") or "")
    template = FAULT_TEMPLATES.get(fault_type)
    if template is None:
        raise TemplateInputRequired(
            code="unsupported_fault_template",
            detail=(
                f"No deterministic test template exists for fault type '{fault_type}'. "
                "Supply explicit test details or use a supported fault type."
            ),
            supported_templates=sorted(FAULT_TEMPLATES.keys()),
        )

    expected_text = redact_sensitive(evidence.get(expected_ref) or "", 1000)
    if not expected_text:
        raise TemplateInputRequired(
            code="expected_behavior_required",
            detail="Supply the intended behavior for this criterion before generating a template draft.",
        )

    criterion = redact_sensitive(evidence.get("criterion") or "Failed criterion", 300)
    params_summary = _format_fault_params(evidence)
    evidence_refs = [expected_ref]
    for optional_key in ("criterion", "actual", "observed_behavior"):
        if evidence.get(optional_key):
            evidence_refs.append(optional_key)
    for key in sorted(evidence.keys()):
        if key.startswith("parameters."):
            evidence_refs.append(key)

    return {
        "setup": template["setup"][:3000],
        "action": template["action"].format(params=params_summary)[:3000],
        "assertion": f"{template['assertion_prefix']} ({criterion}): {expected_text}."[:3000],
        "evidence_references": list(dict.fromkeys(evidence_refs))[:12],
        "open_questions": [template["question"]],
    }


def _split_clauses(text: str) -> List[str]:
    parts = [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", text.strip()) if part.strip()]
    return parts if parts else ([text.strip()] if text.strip() else [])


def _match_template_for_clause(clause: str) -> Optional[Dict[str, Any]]:
    lowered = clause.lower()
    for tmpl in SUPPORTED_REQUIREMENT_TEMPLATES:
        if any(kw in lowered for kw in tmpl["keywords"]):
            return tmpl
    return None


def analyze_requirement_text(
    source_text: str,
    provided_behaviors: Optional[Sequence[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Deterministically decompose requirement text using supported templates or explicit developer structure."""
    if provided_behaviors is not None:
        if not isinstance(provided_behaviors, (list, tuple)) or not provided_behaviors:
            raise TemplateInputRequired(
                code="structured_input_required",
                detail="Supply at least one structured behavior with title, exact excerpt, and optional questions.",
                supported_templates=[t["name"] for t in SUPPORTED_REQUIREMENT_TEMPLATES],
            )
        normalized: List[Dict[str, Any]] = []
        for idx, item in enumerate(provided_behaviors[:12]):
            if not isinstance(item, dict):
                raise TemplateInputRequired(
                    code="structured_input_required",
                    detail=f"Behavior #{idx + 1} must be an object with title, excerpt, and questions.",
                )
            title = redact_sensitive(item.get("title") or "", 250)
            excerpt = str(item.get("excerpt") or "").strip()
            questions = [redact_sensitive(q, 500) for q in (item.get("questions") or []) if str(q).strip()][:8]
            if not title or not excerpt or excerpt not in source_text:
                raise TemplateInputRequired(
                    code="structured_input_required",
                    detail=f"Behavior #{idx + 1} must include a non-empty title and an exact contiguous excerpt from the requirement text.",
                )
            normalized.append({
                "title": title,
                "excerpt": excerpt,
                "questions": questions,
                "answers": [""] * len(questions),
            })
        return normalized

    clauses = _split_clauses(source_text)
    if not clauses or len(clauses) > 12:
        raise TemplateInputRequired(
            code="structured_input_required",
            detail=(
                "Requirement could not be split into 1-12 supported template clauses. "
                "Provide explicit structured behaviors (title, exact excerpt, questions)."
            ),
            supported_templates=[t["name"] for t in SUPPORTED_REQUIREMENT_TEMPLATES],
        )

    behaviors: List[Dict[str, Any]] = []
    for clause in clauses:
        tmpl = _match_template_for_clause(clause)
        if tmpl is None:
            raise TemplateInputRequired(
                code="structured_input_required",
                detail=(
                    f"Clause '{redact_sensitive(clause, 140)}' does not match a supported deterministic template "
                    "(retry, timeout/fallback, outcome display, error rejection, recovery). "
                    "Provide explicit structured behavior details instead."
                ),
                supported_templates=[t["name"] for t in SUPPORTED_REQUIREMENT_TEMPLATES],
            )
        lowered = clause.lower()
        questions: List[str] = []
        for _, hints, prompt in tmpl["questions"]:
            # Ask clarifying question when detail is not explicitly bounded in the clause.
            if not any(h in lowered for h in hints) or tmpl["name"] == "retry_policy":
                questions.append(prompt)
        # Deduplicate while keeping order
        dedup_questions = list(dict.fromkeys(questions))[:8]
        title = clause.rstrip(".!?")[:250]
        behaviors.append({
            "title": title,
            "excerpt": clause,
            "questions": dedup_questions,
            "answers": [""] * len(dedup_questions),
        })
    return behaviors


def generate_requirement_draft(evidence: Dict[str, Any]) -> Dict[str, Any]:
    """Generate a deterministic regression draft from a requirement excerpt and answered decisions."""
    excerpt = redact_sensitive(evidence.get("requirement_excerpt") or "", 1500)
    behavior = redact_sensitive(evidence.get("behavior") or excerpt, 250)
    if not excerpt:
        raise TemplateInputRequired(
            code="requirement_excerpt_required",
            detail="A requirement excerpt is required to generate a deterministic draft.",
        )

    decision_keys = sorted(key for key in evidence if key.startswith("decision_"))
    decisions_summary = "; ".join(f"{key}: {redact_sensitive(evidence[key], 300)}" for key in decision_keys)
    refs = ["requirement_excerpt", *decision_keys]

    setup = f"Prepare the fixture and target preconditions required to exercise behavior '{behavior}'."
    action = f"Trigger the scenario described by '{excerpt}'."
    if decisions_summary:
        assertion = f"Assert behavior matches requirement '{excerpt}' with resolved decisions ({decisions_summary})."
    else:
        assertion = f"Assert observed system behavior satisfies requirement '{excerpt}'."

    return {
        "setup": setup[:3000],
        "action": action[:3000],
        "assertion": assertion[:3000],
        "evidence_references": list(dict.fromkeys(refs))[:12],
        "open_questions": [],
    }


def _default_params_for_fault(fault_type: str, type_parameters: Dict[str, set], parameter_rules: Dict[str, Tuple[Any, Any, Any]]) -> Dict[str, Any]:
    defaults = {
        "duration": 15,
        "timeout": 10,
        "latency_ms": 500,
        "jitter_ms": 50,
        "loss_percent": 15.0,
        "workers": 2,
        "memory_mb": 128,
        "rto_target_seconds": 5.0,
    }
    allowed = type_parameters.get(fault_type, set())
    selected: Dict[str, Any] = {}
    for name in sorted(allowed):
        if name in defaults:
            minimum, maximum, expected_type = parameter_rules[name]
            val = expected_type(defaults[name])
            if minimum <= val <= maximum:
                selected[name] = val
    return selected


def recommend_chaos_experiments(
    supported_types: Sequence[str],
    coverage: Sequence[Dict[str, Any]],
    targets: Sequence[str],
    evidence: Sequence[Dict[str, Any]],
    default_hypotheses: Dict[str, Dict[str, str]],
    type_parameters: Dict[str, set],
    parameter_rules: Dict[str, Tuple[Any, Any, Any]],
) -> List[Dict[str, Any]]:
    """Deterministic coverage-gap and recovery-gap chaos experiment recommender (no LLM)."""
    evidence_by_type: Dict[str, List[Dict[str, Any]]] = {}
    for item in evidence:
        evidence_by_type.setdefault(item["fault_type"], []).append(item)

    coverage_map = {item["fault_type"]: item for item in coverage}
    default_target = targets[0] if targets else ""

    def _priority_key(fault_type: str) -> Tuple[int, int, int]:
        cov = coverage_map.get(fault_type, {})
        count = int(cov.get("completed_experiments") or 0)
        runs = evidence_by_type.get(fault_type, [])
        has_gap = any(
            r.get("verdict") in ("VIOLATED", "PARTIALLY_VALIDATED", "INCONCLUSIVE")
            or r.get("recovery_status") not in (None, "RECOVERED")
            for r in runs
        )
        # 0: never tested, 1: tested with recovery/verdict gap, 2: tested and validated
        tier = 0 if count == 0 else (1 if has_gap else 2)
        latest_id = int(cov.get("latest_experiment_id") or 0)
        return (tier, count, latest_id)

    ordered_types = sorted(supported_types, key=_priority_key)[:3]
    proposals: List[Dict[str, Any]] = []
    for fault_type in ordered_types:
        cov = coverage_map.get(fault_type, {})
        runs = evidence_by_type.get(fault_type, [])
        defaults = default_hypotheses.get(fault_type, {})
        params = _default_params_for_fault(fault_type, type_parameters, parameter_rules)
        evidence_ids = [int(r["id"]) for r in runs[:3]]
        open_questions: List[str] = []
        if not default_target:
            open_questions.append("No target container is registered in the project profile; confirm the target container before queuing.")
        open_questions.append("Provide or verify an HTTP health probe URL if steady-state recovery SLA measurement is required.")

        if cov.get("completed_experiments", 0) == 0:
            rationale = (
                f"Deterministic coverage rule: '{fault_type}' has 0 completed experiments in recent project history."
            )
        else:
            verdict = runs[0].get("verdict", "UNKNOWN") if runs else "UNKNOWN"
            rationale = (
                f"Deterministic coverage rule: '{fault_type}' has {cov.get('completed_experiments', 0)} completed run(s); "
                f"latest observed verdict was {verdict}."
            )

        pass_criteria = (
            f"Availability remains resilient and service recovers within {params.get('rto_target_seconds', 5.0)}s RTO."
        )
        proposals.append({
            "title": f"Validate {fault_type.replace('_', ' ')} resilience",
            "fault_type": fault_type,
            "target": default_target,
            "hypothesis": defaults.get("hypothesis") or f"Service absorbs {fault_type} within approved bounds.",
            "expected_behavior": defaults.get("expected_behavior") or "Service recovers cleanly without persistent failure.",
            "pass_criteria": pass_criteria[:700],
            "parameters": params,
            "rationale": rationale[:1000],
            "evidence_run_ids": evidence_ids,
            "open_questions": open_questions[:6],
        })
    return proposals

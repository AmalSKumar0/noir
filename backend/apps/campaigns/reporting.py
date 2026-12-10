"""Deterministic, evidence-backed final campaign report generator (no LLM)."""

from typing import Any, Dict, List

from django.utils import timezone

from apps.intelligence.contracts import EngineMode

from .models import ActiveFaultLease, CampaignReport, TestingCampaign


def generate_campaign_report(campaign: TestingCampaign) -> CampaignReport:
    """Build and persist an auditable, deterministic report for a campaign."""
    items = list(campaign.items.select_related("approval__draft").order_by("order_index", "id"))
    attempts = list(
        campaign.attempts.select_related("test_run", "decision_record").order_by("created_at", "id")
    )
    fault_leases = list(campaign.fault_leases.order_by("created_at", "id"))
    safety_events = list(
        campaign.events.filter(
            event_type__in=["safety_event", "emergency_stop", "lease_expired", "cleanup_event"]
        ).order_by("created_at", "id")
    )

    tests_selected = len(items)
    tests_executed = sum(1 for item in items if item.attempts_completed > 0)
    tests_not_executed = [item.test_id for item in items if item.attempts_completed == 0]
    tests_passed = sum(
        1 for item in items if item.attempts_completed > 0 and item.status == "passed"
    )
    tests_failed_assertion = sum(1 for item in items if item.status == "failed")
    tests_failed_infra = sum(1 for item in items if item.status == "error")
    tests_skipped = sum(1 for item in items if item.status == "skipped")

    total_duration_seconds = None
    if campaign.started_at:
        end_ts = campaign.completed_at or timezone.now()
        total_duration_seconds = round(max(0.0, (end_ts - campaign.started_at).total_seconds()), 2)

    utilization_pct = (
        round((campaign.attempts_completed / campaign.max_total_attempts) * 100.0, 1)
        if campaign.max_total_attempts > 0
        else 0.0
    )

    test_summaries: List[Dict[str, Any]] = []
    for item in items:
        item_attempts = [a for a in attempts if a.item_id == item.pk]
        test_summaries.append({
            "test_id": item.test_id,
            "pinned_revision": item.pinned_revision,
            "pinned_digest": item.pinned_digest,
            "mandatory": item.mandatory,
            "status": item.status,
            "executed": item.attempts_completed > 0,
            "not_executed": item.attempts_completed == 0,
            "attempts_completed": item.attempts_completed,
            "max_attempts": min(item.max_attempts, campaign.max_attempts_per_test),
            "last_decision": item.last_decision,
            "last_decision_reason": item.last_decision_reason,
            "attempt_uids": [str(a.attempt_uid) for a in item_attempts],
            "run_ids": [a.test_run_id for a in item_attempts if a.test_run_id is not None],
        })

    execution_records = [
        {
            "attempt_uid": str(a.attempt_uid),
            "test_id": a.test_id,
            "test_revision": a.test_revision,
            "attempt_number": a.attempt_number,
            "infra_retry_number": a.infra_retry_number,
            "status": a.status,
            "assertion_outcome": a.assertion_outcome or None,
            "duration_ms": a.duration_ms,
            "run_id": a.test_run_id,
            "decision_id": a.decision_record_id,
            "decision": a.decision,
            "decision_reason": a.decision_reason,
            "safety_status": a.safety_status,
            "cleanup_status": a.cleanup_status,
        }
        for a in attempts
    ]

    cleanup_outcomes = [
        {
            "fault_lease_id": fl.pk,
            "fault_type": fl.fault_type,
            "target": fl.target,
            "status": fl.status,
            "cleaned_at": fl.cleaned_at.isoformat() if fl.cleaned_at else None,
            "verified_by_runner": fl.verified_by_runner,
            "verification_details": fl.verification_details,
        }
        for fl in fault_leases
    ]

    uncertainties: List[str] = [
        "Execution governed by deterministic local policies (trained ML predictive model is not active).",
        "Passing fixed-budget assertions or exhausted budgets do not prove complete application reliability.",
    ]
    if tests_not_executed:
        uncertainties.append(
            f"{len(tests_not_executed)} selected test(s) were not executed ({', '.join(tests_not_executed[:10])}) "
            "and must not be treated as passing."
        )
    if campaign.error_attempts > 0:
        uncertainties.append(
            f"{campaign.error_attempts} attempt(s) ended with runner, fixture, or infrastructure errors."
        )
    if campaign.cleanup_status in (
        TestingCampaign.CleanupStatus.INCOMPLETE,
        TestingCampaign.CleanupStatus.FAILED,
        TestingCampaign.CleanupStatus.INTERVENTION_REQUIRED,
    ):
        uncertainties.append(
            f"Fault cleanup status is '{campaign.cleanup_status}'; manual verification of target state is required."
        )

    report_data = {
        "schema_version": "1.0.0",
        "engine_mode": EngineMode.DETERMINISTIC_LOCAL,
        "ml_model_available": False,
        "campaign_id": campaign.pk,
        "campaign_uid": str(campaign.campaign_uid),
        "project_id": campaign.project_id,
        "name": campaign.name,
        "objective": campaign.objective,
        "environment": campaign.environment,
        "commit_sha": campaign.commit_sha,
        "strategy": campaign.strategy,
        "status": campaign.status,
        "final_outcome": campaign.final_outcome or campaign.status,
        "stopping_reason": campaign.stop_reason or "Campaign reached terminal state.",
        "summary": {
            "tests_selected": tests_selected,
            "tests_executed": tests_executed,
            "tests_not_executed_count": len(tests_not_executed),
            "tests_not_executed": tests_not_executed,
            "tests_passed": tests_passed,
            "assertion_failures": campaign.failed_attempts,
            "tests_with_assertion_failures": tests_failed_assertion,
            "infrastructure_failures": campaign.error_attempts,
            "tests_with_infrastructure_failures": tests_failed_infra,
            "tests_skipped": tests_skipped,
        },
        "budget_utilization": {
            "attempts_reserved": campaign.attempts_reserved,
            "attempts_completed": campaign.attempts_completed,
            "max_total_attempts": campaign.max_total_attempts,
            "infra_retries_count": campaign.infra_retries_count,
            "utilization_percent": utilization_pct,
        },
        "total_execution_time_seconds": total_duration_seconds,
        "cleanup_status": campaign.cleanup_status,
        "cleanup_outcomes": cleanup_outcomes,
        "safety_events": [
            {
                "id": ev.pk,
                "event_type": ev.event_type,
                "reason": ev.reason,
                "metadata": ev.metadata,
                "created_at": ev.created_at.isoformat(),
            }
            for ev in safety_events
        ],
        "tests": test_summaries,
        "execution_records": execution_records,
        "remaining_uncertainties": uncertainties,
        "generated_at": timezone.now().isoformat(),
    }

    report, _ = CampaignReport.objects.update_or_create(
        campaign=campaign,
        defaults={"schema_version": "1.0.0", "report_data": report_data},
    )
    return report

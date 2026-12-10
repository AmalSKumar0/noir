"""Validated campaign lifecycle state machine with transactional audit events."""

import logging
from typing import Any, Dict, Optional

from django.db import transaction
from django.utils import timezone

from apps.projects.views import broadcast_fault_event

from .models import CampaignEvent, TestingCampaign

logger = logging.getLogger("apps.campaigns")

S = TestingCampaign.Status

VALID_TRANSITIONS = {
    S.DRAFT: {S.QUEUED, S.RUNNING, S.CANCELLED, S.SAFETY_ABORTED},
    S.QUEUED: {S.RUNNING, S.PAUSING, S.PAUSED, S.CANCELLING, S.CANCELLED, S.TIMED_OUT, S.SAFETY_ABORTED},
    S.RUNNING: {S.PAUSING, S.PAUSED, S.CANCELLING, S.CLEANING_UP, S.COMPLETED, S.FAILED, S.TIMED_OUT, S.SAFETY_ABORTED},
    S.PAUSING: {S.PAUSED, S.CANCELLING, S.CLEANING_UP, S.TIMED_OUT, S.SAFETY_ABORTED},
    S.PAUSED: {S.RUNNING, S.CANCELLING, S.CLEANING_UP, S.CANCELLED, S.TIMED_OUT, S.SAFETY_ABORTED},
    S.CANCELLING: {S.CLEANING_UP, S.CANCELLED, S.SAFETY_ABORTED},
    S.CLEANING_UP: {S.COMPLETED, S.FAILED, S.CANCELLED, S.TIMED_OUT, S.SAFETY_ABORTED},
    S.COMPLETED: set(),
    S.FAILED: set(),
    S.CANCELLED: set(),
    S.TIMED_OUT: set(),
    S.SAFETY_ABORTED: set(),
}

TERMINAL_STATUSES = {S.COMPLETED, S.FAILED, S.CANCELLED, S.TIMED_OUT, S.SAFETY_ABORTED}


class InvalidStateTransition(Exception):
    """Raised when an invalid campaign state transition is attempted."""

    def __init__(self, from_status: str, to_status: str, detail: str = ""):
        self.from_status = from_status
        self.to_status = to_status
        super().__init__(detail or f"Invalid campaign transition from '{from_status}' to '{to_status}'.")


def record_campaign_event(
    campaign: TestingCampaign,
    event_type: str,
    reason: str = "",
    actor=None,
    from_status: str = "",
    to_status: str = "",
    metadata: Optional[Dict[str, Any]] = None,
) -> CampaignEvent:
    event = CampaignEvent.objects.create(
        campaign=campaign,
        actor=actor,
        event_type=event_type,
        from_status=from_status,
        to_status=to_status,
        reason=reason,
        metadata=metadata or {},
    )
    try:
        broadcast_fault_event(
            campaign.project,
            {
                "type": f"campaign.{event_type}",
                "campaign_id": campaign.pk,
                "status": campaign.status,
                "cleanup_status": campaign.cleanup_status,
                "reason": reason,
                "timestamp": event.created_at.isoformat(),
            },
        )
    except Exception:
        pass
    return event


def transition_campaign(
    campaign_id: int,
    to_status: str,
    reason: str = "",
    actor=None,
    metadata: Optional[Dict[str, Any]] = None,
    extra_updates: Optional[Dict[str, Any]] = None,
    event_type: str = "state_transition",
) -> TestingCampaign:
    """Atomically validate and execute a campaign state transition with audit logging."""
    with transaction.atomic():
        campaign = TestingCampaign.objects.select_for_update().get(pk=campaign_id)
        from_status = campaign.status
        if to_status == from_status:
            return campaign
        allowed = VALID_TRANSITIONS.get(from_status, set())
        if to_status not in allowed:
            raise InvalidStateTransition(from_status, to_status)

        now = timezone.now()
        campaign.status = to_status
        if reason and to_status in (TERMINAL_STATUSES | {S.PAUSING, S.PAUSED, S.CANCELLING, S.CLEANING_UP}):
            campaign.stop_reason = reason
        if to_status == S.RUNNING and campaign.started_at is None:
            campaign.started_at = now
        if to_status == S.PAUSED:
            campaign.paused_at = now
        if to_status in TERMINAL_STATUSES:
            campaign.completed_at = now
            if not campaign.final_outcome:
                campaign.final_outcome = to_status

        update_fields = ["status", "stop_reason", "started_at", "paused_at", "completed_at", "final_outcome", "updated_at"]
        if extra_updates:
            for field, val in extra_updates.items():
                setattr(campaign, field, val)
                if field not in update_fields:
                    update_fields.append(field)

        campaign.save(update_fields=update_fields)
        record_campaign_event(
            campaign=campaign,
            event_type=event_type,
            from_status=from_status,
            to_status=to_status,
            reason=reason,
            actor=actor,
            metadata=metadata,
        )
        logger.info(
            "Campaign transition id=%s %s->%s reason=%s",
            campaign.pk,
            from_status,
            to_status,
            reason,
        )
        return campaign

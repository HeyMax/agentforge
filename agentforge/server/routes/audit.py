"""Audit log and statistics routes."""

from __future__ import annotations

from fastapi import APIRouter, Request

from agentforge.observability.audit import EventType
from agentforge.server.app import get_state
from agentforge.server.schemas import AuditEventResponse, StatsResponse

router = APIRouter(tags=["Audit & Stats"])


@router.get("/audit", response_model=list[AuditEventResponse])
def query_audit(
    request: Request,
    event_type: str | None = None,
    actor: str | None = None,
    target: str | None = None,
    limit: int = 100,
):
    """Query audit events with optional filters."""
    state = get_state(request)

    et = None
    if event_type:
        try:
            et = EventType(event_type)
        except ValueError:
            pass

    events = state.audit.query(event_type=et, actor=actor, target=target, limit=limit)
    return [
        AuditEventResponse(
            event_type=e.event_type.value,
            actor=e.actor,
            action=e.action,
            target=e.target,
            details=e.details,
            result=e.result,
            timestamp=e.timestamp.isoformat(),
        )
        for e in events
    ]


@router.get("/stats", response_model=StatsResponse)
def get_stats(request: Request):
    """Get system-wide statistics."""
    state = get_state(request)

    pending_count = sum(
        1 for req in state.approval_requests.values()
        if req.status.value == "pending"
    )

    return StatsResponse(
        registry=state.registry.stats(),
        agents_count=len(state.agents),
        audit_counts=state.audit.count_by_type(),
        pending_approvals=pending_count,
    )

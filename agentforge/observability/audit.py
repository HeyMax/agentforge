"""Audit logger - immutable record of all significant events."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)


class EventType(str, Enum):
    """Types of auditable events."""

    KNOWLEDGE_ACCESS = "knowledge_access"
    KNOWLEDGE_UPDATE = "knowledge_update"
    PERMISSION_DENIED = "permission_denied"
    APPROVAL_REQUESTED = "approval_requested"
    APPROVAL_DECIDED = "approval_decided"
    AGENT_ACTION = "agent_action"
    SYSTEM_EVENT = "system_event"


@dataclass
class AuditEvent:
    """An immutable audit event record.

    Captures: who did what, when, why, and with what result.
    """

    event_type: EventType
    actor: str  # who (agent_id or user_id)
    action: str  # what
    target: str = ""  # on what (source_id, request_id, etc.)
    details: dict[str, Any] = field(default_factory=dict)
    result: str = ""  # outcome
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_type": self.event_type.value,
            "actor": self.actor,
            "action": self.action,
            "target": self.target,
            "details": self.details,
            "result": self.result,
            "timestamp": self.timestamp.isoformat(),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)


class AuditLogger:
    """Central audit log for all system events.

    Provides an append-only event store with querying capabilities.
    For production, extend with database persistence or log shipping.

    Example:
        >>> audit = AuditLogger()
        >>> audit.log(AuditEvent(
        ...     event_type=EventType.KNOWLEDGE_ACCESS,
        ...     actor="agent-sales-1",
        ...     action="query_knowledge",
        ...     target="source-product-catalog",
        ...     result="success",
        ... ))
    """

    def __init__(self, enable_python_logging: bool = True) -> None:
        self._events: list[AuditEvent] = []
        self._enable_logging = enable_python_logging

    def log(self, event: AuditEvent) -> None:
        """Record an audit event."""
        self._events.append(event)
        if self._enable_logging:
            logger.info(
                "[AUDIT] %s | actor=%s | action=%s | target=%s | result=%s",
                event.event_type.value, event.actor, event.action,
                event.target, event.result,
            )

    def log_knowledge_access(
        self, agent_id: str, source_id: str, allowed: bool
    ) -> None:
        """Convenience: log a knowledge access event."""
        self.log(AuditEvent(
            event_type=EventType.KNOWLEDGE_ACCESS if allowed else EventType.PERMISSION_DENIED,
            actor=agent_id,
            action="knowledge_access",
            target=source_id,
            result="allowed" if allowed else "denied",
        ))

    def log_approval(
        self, agent_id: str, request_id: str, status: str, approver: str = ""
    ) -> None:
        """Convenience: log an approval event."""
        self.log(AuditEvent(
            event_type=EventType.APPROVAL_DECIDED,
            actor=approver or agent_id,
            action="approval_decision",
            target=request_id,
            details={"status": status},
            result=status,
        ))

    def query(
        self,
        event_type: EventType | None = None,
        actor: str | None = None,
        target: str | None = None,
        limit: int = 100,
    ) -> list[AuditEvent]:
        """Query audit events with optional filters."""
        results = self._events
        if event_type is not None:
            results = [e for e in results if e.event_type == event_type]
        if actor is not None:
            results = [e for e in results if e.actor == actor]
        if target is not None:
            results = [e for e in results if e.target == target]
        return results[-limit:]

    def count_by_type(self) -> dict[str, int]:
        """Get event counts grouped by type."""
        counts: dict[str, int] = {}
        for event in self._events:
            key = event.event_type.value
            counts[key] = counts.get(key, 0) + 1
        return counts

    def export_json(self) -> str:
        """Export all audit events as JSON."""
        return json.dumps(
            [e.to_dict() for e in self._events],
            ensure_ascii=False,
            indent=2,
        )

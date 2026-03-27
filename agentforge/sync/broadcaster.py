"""Knowledge change broadcaster - publishes knowledge update events."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable

logger = logging.getLogger(__name__)


class ChangeType(str, Enum):
    """Types of knowledge changes."""

    CREATED = "created"
    UPDATED = "updated"
    DELETED = "deleted"


@dataclass
class ChangeEvent:
    """A knowledge change event."""

    source_id: str
    source_name: str
    change_type: ChangeType
    new_version: int
    old_content: Any = None
    new_content: Any = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "source_name": self.source_name,
            "change_type": self.change_type.value,
            "new_version": self.new_version,
            "timestamp": self.timestamp.isoformat(),
        }


# Callback type: receives a ChangeEvent
ChangeCallback = Callable[[ChangeEvent], None]


class KnowledgeBroadcaster:
    """Broadcasts knowledge change events to subscribers.

    In-memory pub/sub implementation. For production, extend with
    Redis Pub/Sub, Kafka, or other message brokers.

    Example:
        >>> broadcaster = KnowledgeBroadcaster()
        >>> broadcaster.subscribe("source-1", my_callback)
        >>> broadcaster.publish(event)  # my_callback gets called
    """

    def __init__(self) -> None:
        # source_id -> list of (subscriber_id, callback)
        self._subscribers: dict[str, list[tuple[str, ChangeCallback]]] = {}
        # Global subscribers (receive all events)
        self._global_subscribers: list[tuple[str, ChangeCallback]] = []
        self._event_history: list[ChangeEvent] = []

    def subscribe(
        self, source_id: str, callback: ChangeCallback, subscriber_id: str = ""
    ) -> None:
        """Subscribe to changes for a specific knowledge source."""
        if source_id not in self._subscribers:
            self._subscribers[source_id] = []
        self._subscribers[source_id].append((subscriber_id, callback))
        logger.debug("Subscriber '%s' registered for source '%s'", subscriber_id, source_id)

    def subscribe_all(self, callback: ChangeCallback, subscriber_id: str = "") -> None:
        """Subscribe to all knowledge change events."""
        self._global_subscribers.append((subscriber_id, callback))
        logger.debug("Global subscriber '%s' registered", subscriber_id)

    def unsubscribe(self, source_id: str, subscriber_id: str) -> bool:
        """Unsubscribe from a specific source's events."""
        if source_id not in self._subscribers:
            return False
        before = len(self._subscribers[source_id])
        self._subscribers[source_id] = [
            (sid, cb) for sid, cb in self._subscribers[source_id] if sid != subscriber_id
        ]
        return len(self._subscribers[source_id]) < before

    def publish(self, event: ChangeEvent) -> int:
        """Publish a change event to all relevant subscribers.

        Returns:
            Number of subscribers notified.
        """
        self._event_history.append(event)
        notified = 0

        # Notify source-specific subscribers
        for subscriber_id, callback in self._subscribers.get(event.source_id, []):
            try:
                callback(event)
                notified += 1
            except Exception as e:
                logger.error(
                    "Error notifying subscriber '%s': %s", subscriber_id, e
                )

        # Notify global subscribers
        for subscriber_id, callback in self._global_subscribers:
            try:
                callback(event)
                notified += 1
            except Exception as e:
                logger.error(
                    "Error notifying global subscriber '%s': %s", subscriber_id, e
                )

        logger.info(
            "Published %s event for '%s' v%d to %d subscribers",
            event.change_type.value, event.source_name, event.new_version, notified,
        )
        return notified

    def get_event_history(
        self, source_id: str | None = None
    ) -> list[ChangeEvent]:
        """Get event history, optionally filtered by source."""
        if source_id is None:
            return list(self._event_history)
        return [e for e in self._event_history if e.source_id == source_id]

"""In-memory sync backend implementation."""

from __future__ import annotations

import logging
from typing import Callable

from agentforge.sync.backend import SyncBackend, ChangeCallback
from agentforge.sync.broadcaster import ChangeEvent

logger = logging.getLogger(__name__)


class MemorySyncBackend(SyncBackend):
    """In-memory pub/sub implementation.

    Suitable for single-process development and testing.
    All subscriptions and events are stored in memory.

    Example:
        >>> backend = MemorySyncBackend()
        >>> backend.subscribe("src-1", my_callback, "agent-1")
        >>> backend.publish(event)
    """

    def __init__(self) -> None:
        self._subscribers: dict[str, list[tuple[str, ChangeCallback]]] = {}
        self._global_subscribers: list[tuple[str, ChangeCallback]] = []
        self._event_history: list[ChangeEvent] = []

    def subscribe(self, source_id: str, callback: ChangeCallback, subscriber_id: str = "") -> None:
        if source_id not in self._subscribers:
            self._subscribers[source_id] = []
        self._subscribers[source_id].append((subscriber_id, callback))

    def subscribe_all(self, callback: ChangeCallback, subscriber_id: str = "") -> None:
        self._global_subscribers.append((subscriber_id, callback))

    def unsubscribe(self, source_id: str, subscriber_id: str) -> bool:
        if source_id not in self._subscribers:
            return False
        before = len(self._subscribers[source_id])
        self._subscribers[source_id] = [
            (sid, cb) for sid, cb in self._subscribers[source_id] if sid != subscriber_id
        ]
        return len(self._subscribers[source_id]) < before

    def publish(self, event: ChangeEvent) -> int:
        self._event_history.append(event)
        notified = 0

        for subscriber_id, callback in self._subscribers.get(event.source_id, []):
            try:
                callback(event)
                notified += 1
            except Exception as e:
                logger.error("Error notifying subscriber '%s': %s", subscriber_id, e)

        for subscriber_id, callback in self._global_subscribers:
            try:
                callback(event)
                notified += 1
            except Exception as e:
                logger.error("Error notifying global subscriber '%s': %s", subscriber_id, e)

        return notified

    def get_event_history(self, source_id: str | None = None) -> list[ChangeEvent]:
        if source_id is None:
            return list(self._event_history)
        return [e for e in self._event_history if e.source_id == source_id]

"""Knowledge subscriber - agent-side subscription management."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Callable

from agentforge.sync.broadcaster import ChangeEvent, KnowledgeBroadcaster

logger = logging.getLogger(__name__)


@dataclass
class SubscriptionRecord:
    """Tracks what an agent is subscribed to and received events."""

    source_id: str
    source_name: str
    received_events: list[ChangeEvent] = field(default_factory=list)


class KnowledgeSubscriber:
    """Agent-side knowledge subscription manager.

    Wraps the broadcaster to provide a convenient API for agents to
    subscribe to knowledge changes and track received updates.

    Example:
        >>> subscriber = KnowledgeSubscriber("agent-1", broadcaster)
        >>> subscriber.subscribe("source-id", "Product Catalog")
        >>> # When knowledge changes, subscriber.get_updates() returns new events
    """

    def __init__(self, agent_id: str, broadcaster: KnowledgeBroadcaster) -> None:
        self._agent_id = agent_id
        self._broadcaster = broadcaster
        self._subscriptions: dict[str, SubscriptionRecord] = {}
        self._custom_handlers: dict[str, Callable[[ChangeEvent], None]] = {}

    @property
    def agent_id(self) -> str:
        return self._agent_id

    def subscribe(
        self,
        source_id: str,
        source_name: str = "",
        handler: Callable[[ChangeEvent], None] | None = None,
    ) -> None:
        """Subscribe to a knowledge source's changes.

        Args:
            source_id: The knowledge source to subscribe to.
            source_name: Human-readable name (for logging).
            handler: Optional custom handler called on each event.
        """
        record = SubscriptionRecord(source_id=source_id, source_name=source_name)
        self._subscriptions[source_id] = record

        if handler:
            self._custom_handlers[source_id] = handler

        def _on_event(event: ChangeEvent) -> None:
            record.received_events.append(event)
            logger.info(
                "Agent '%s' received %s event for '%s' v%d",
                self._agent_id, event.change_type.value,
                event.source_name, event.new_version,
            )
            if source_id in self._custom_handlers:
                self._custom_handlers[source_id](event)

        self._broadcaster.subscribe(source_id, _on_event, subscriber_id=self._agent_id)

    def unsubscribe(self, source_id: str) -> bool:
        """Unsubscribe from a knowledge source."""
        self._subscriptions.pop(source_id, None)
        self._custom_handlers.pop(source_id, None)
        return self._broadcaster.unsubscribe(source_id, self._agent_id)

    def get_updates(self, source_id: str | None = None) -> list[ChangeEvent]:
        """Get all received update events.

        Args:
            source_id: If provided, only return events for this source.
        """
        if source_id:
            record = self._subscriptions.get(source_id)
            return list(record.received_events) if record else []

        all_events: list[ChangeEvent] = []
        for record in self._subscriptions.values():
            all_events.extend(record.received_events)
        all_events.sort(key=lambda e: e.timestamp)
        return all_events

    def list_subscriptions(self) -> list[dict[str, Any]]:
        """List all active subscriptions."""
        return [
            {
                "source_id": r.source_id,
                "source_name": r.source_name,
                "events_received": len(r.received_events),
            }
            for r in self._subscriptions.values()
        ]

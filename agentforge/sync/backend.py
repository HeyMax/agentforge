"""Abstract sync backend interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable

from agentforge.sync.broadcaster import ChangeEvent

ChangeCallback = Callable[[ChangeEvent], None]


class SyncBackend(ABC):
    """Abstract interface for knowledge change synchronization backends.

    Implementations must provide publish/subscribe/unsubscribe semantics.
    """

    @abstractmethod
    def subscribe(self, source_id: str, callback: ChangeCallback, subscriber_id: str = "") -> None:
        """Subscribe to changes for a specific knowledge source."""

    @abstractmethod
    def subscribe_all(self, callback: ChangeCallback, subscriber_id: str = "") -> None:
        """Subscribe to all knowledge change events."""

    @abstractmethod
    def unsubscribe(self, source_id: str, subscriber_id: str) -> bool:
        """Unsubscribe from a specific source's events."""

    @abstractmethod
    def publish(self, event: ChangeEvent) -> int:
        """Publish a change event. Returns number of subscribers notified."""

    @abstractmethod
    def get_event_history(self, source_id: str | None = None) -> list[ChangeEvent]:
        """Get event history, optionally filtered by source."""


def create_sync_backend(
    backend_type: str = "memory",
    **kwargs,
) -> SyncBackend:
    """Factory function to create a sync backend.

    Args:
        backend_type: "memory" or "redis"
        **kwargs: Backend-specific configuration.
            For redis: url (str), channel_prefix (str)

    Returns:
        Configured SyncBackend instance.
    """
    if backend_type == "memory":
        from agentforge.sync.memory import MemorySyncBackend
        return MemorySyncBackend()
    elif backend_type == "redis":
        from agentforge.sync.redis import RedisSyncBackend
        return RedisSyncBackend(**kwargs)
    else:
        raise ValueError(f"Unknown backend type: {backend_type}. Use 'memory' or 'redis'.")

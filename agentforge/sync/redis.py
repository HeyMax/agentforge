"""Redis-based sync backend for production multi-process/multi-machine deployment."""

from __future__ import annotations

import json
import logging
import threading
from typing import Callable

from agentforge.sync.backend import SyncBackend, ChangeCallback
from agentforge.sync.broadcaster import ChangeEvent, ChangeType

logger = logging.getLogger(__name__)

try:
    import redis
except ImportError:
    redis = None  # type: ignore[assignment]


class RedisSyncBackend(SyncBackend):
    """Redis Pub/Sub implementation for distributed knowledge sync.

    Uses Redis Pub/Sub channels for real-time event broadcasting across
    multiple processes and machines.

    Requires: pip install agentforge[redis]

    Args:
        url: Redis connection URL (default: redis://localhost:6379)
        channel_prefix: Prefix for Redis channel names (default: agentforge)

    Example:
        >>> backend = RedisSyncBackend(url="redis://localhost:6379")
        >>> backend.subscribe("src-1", my_callback, "agent-1")
        >>> backend.publish(event)
    """

    def __init__(
        self,
        url: str = "redis://localhost:6379",
        channel_prefix: str = "agentforge",
    ) -> None:
        if redis is None:
            raise ImportError(
                "Redis backend requires the 'redis' package. "
                "Install it with: pip install agentforge[redis]"
            )

        self._redis = redis.Redis.from_url(url, decode_responses=True)
        self._prefix = channel_prefix
        self._subscribers: dict[str, list[tuple[str, ChangeCallback]]] = {}
        self._global_subscribers: list[tuple[str, ChangeCallback]] = []
        self._event_history: list[ChangeEvent] = []
        self._pubsub = self._redis.pubsub()
        self._listener_thread: threading.Thread | None = None
        self._running = False

    def _channel_name(self, source_id: str) -> str:
        return f"{self._prefix}:sync:{source_id}"

    def _global_channel(self) -> str:
        return f"{self._prefix}:sync:__all__"

    def _start_listener(self) -> None:
        """Start the background listener thread if not already running."""
        if self._running:
            return
        self._running = True
        self._listener_thread = threading.Thread(target=self._listen, daemon=True)
        self._listener_thread.start()

    def _listen(self) -> None:
        """Background thread: receive Redis messages and dispatch to callbacks."""
        for message in self._pubsub.listen():
            if not self._running:
                break
            if message["type"] != "message":
                continue
            try:
                data = json.loads(message["data"])
                event = ChangeEvent(
                    source_id=data["source_id"],
                    source_name=data["source_name"],
                    change_type=ChangeType(data["change_type"]),
                    new_version=data["new_version"],
                )
                self._dispatch_local(event, message["channel"])
            except Exception as e:
                logger.error("Error processing Redis message: %s", e)

    def _dispatch_local(self, event: ChangeEvent, channel: str) -> None:
        """Dispatch event to local in-process callbacks."""
        # Source-specific subscribers
        for subscriber_id, callback in self._subscribers.get(event.source_id, []):
            try:
                callback(event)
            except Exception as e:
                logger.error("Error in subscriber callback '%s': %s", subscriber_id, e)

        # Global subscribers (only if this came from the global channel or a source channel)
        for subscriber_id, callback in self._global_subscribers:
            try:
                callback(event)
            except Exception as e:
                logger.error("Error in global subscriber '%s': %s", subscriber_id, e)

    def subscribe(self, source_id: str, callback: ChangeCallback, subscriber_id: str = "") -> None:
        if source_id not in self._subscribers:
            self._subscribers[source_id] = []
            self._pubsub.subscribe(self._channel_name(source_id))
        self._subscribers[source_id].append((subscriber_id, callback))
        self._start_listener()

    def subscribe_all(self, callback: ChangeCallback, subscriber_id: str = "") -> None:
        if not self._global_subscribers:
            self._pubsub.subscribe(self._global_channel())
        self._global_subscribers.append((subscriber_id, callback))
        self._start_listener()

    def unsubscribe(self, source_id: str, subscriber_id: str) -> bool:
        if source_id not in self._subscribers:
            return False
        before = len(self._subscribers[source_id])
        self._subscribers[source_id] = [
            (sid, cb) for sid, cb in self._subscribers[source_id] if sid != subscriber_id
        ]
        removed = len(self._subscribers[source_id]) < before
        if not self._subscribers[source_id]:
            self._pubsub.unsubscribe(self._channel_name(source_id))
            del self._subscribers[source_id]
        return removed

    def publish(self, event: ChangeEvent) -> int:
        self._event_history.append(event)
        payload = json.dumps(event.to_dict())

        # Publish to source-specific channel
        source_count = self._redis.publish(self._channel_name(event.source_id), payload)
        # Publish to global channel
        global_count = self._redis.publish(self._global_channel(), payload)

        total = source_count + global_count
        logger.info(
            "Published %s event for '%s' v%d to Redis (%d receivers)",
            event.change_type.value, event.source_name, event.new_version, total,
        )
        return total

    def get_event_history(self, source_id: str | None = None) -> list[ChangeEvent]:
        """Get local event history (in-process only; Redis doesn't persist pub/sub)."""
        if source_id is None:
            return list(self._event_history)
        return [e for e in self._event_history if e.source_id == source_id]

    def close(self) -> None:
        """Stop the listener and clean up Redis connections."""
        self._running = False
        self._pubsub.close()
        self._redis.close()

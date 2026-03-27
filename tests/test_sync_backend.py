"""Tests for the sync backend abstraction and implementations."""

from unittest.mock import MagicMock, patch

from agentforge.sync.backend import create_sync_backend
from agentforge.sync.memory import MemorySyncBackend
from agentforge.sync.broadcaster import ChangeEvent, ChangeType


def _make_event(source_id: str = "src-1") -> ChangeEvent:
    return ChangeEvent(
        source_id=source_id,
        source_name="Test",
        change_type=ChangeType.UPDATED,
        new_version=2,
    )


# ─── Memory Backend Tests ───

def test_memory_backend_publish_subscribe():
    backend = MemorySyncBackend()
    received = []
    backend.subscribe("src-1", lambda e: received.append(e), "sub-1")
    count = backend.publish(_make_event())
    assert count == 1
    assert len(received) == 1


def test_memory_backend_global_subscribe():
    backend = MemorySyncBackend()
    received = []
    backend.subscribe_all(lambda e: received.append(e), "global")
    backend.publish(_make_event("a"))
    backend.publish(_make_event("b"))
    assert len(received) == 2


def test_memory_backend_unsubscribe():
    backend = MemorySyncBackend()
    received = []
    backend.subscribe("src-1", lambda e: received.append(e), "sub-1")
    assert backend.unsubscribe("src-1", "sub-1") is True
    backend.publish(_make_event())
    assert len(received) == 0


def test_memory_backend_event_history():
    backend = MemorySyncBackend()
    backend.publish(_make_event("a"))
    backend.publish(_make_event("b"))
    assert len(backend.get_event_history()) == 2
    assert len(backend.get_event_history("a")) == 1


# ─── Factory Tests ───

def test_create_memory_backend():
    backend = create_sync_backend("memory")
    assert isinstance(backend, MemorySyncBackend)


def test_create_unknown_backend():
    try:
        create_sync_backend("unknown")
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "unknown" in str(e).lower()


# ─── Redis Backend Tests (mocked) ───

def test_redis_backend_with_mock():
    """Test Redis backend with mocked Redis client by patching at instance level."""
    from agentforge.sync.redis import RedisSyncBackend

    mock_client = MagicMock()
    mock_pubsub = MagicMock()
    mock_client.pubsub.return_value = mock_pubsub
    mock_client.publish.return_value = 1

    with patch("agentforge.sync.redis.redis") as mock_redis_pkg:
        mock_redis_pkg.Redis.from_url.return_value = mock_client

        backend = RedisSyncBackend(url="redis://localhost:6379")

        # Test publish
        event = _make_event()
        backend.publish(event)
        assert mock_client.publish.call_count == 2  # source channel + global channel

        # Test event history
        assert len(backend.get_event_history()) == 1

        # Test close
        backend.close()
        mock_pubsub.close.assert_called_once()
        mock_client.close.assert_called_once()

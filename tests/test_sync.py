"""Tests for the knowledge sync module."""

from agentforge.sync.broadcaster import KnowledgeBroadcaster, ChangeEvent, ChangeType
from agentforge.sync.subscriber import KnowledgeSubscriber


def _make_event(source_id: str = "src-1") -> ChangeEvent:
    return ChangeEvent(
        source_id=source_id,
        source_name="Test Source",
        change_type=ChangeType.UPDATED,
        new_version=2,
    )


def test_broadcaster_publish():
    broadcaster = KnowledgeBroadcaster()
    received = []
    broadcaster.subscribe("src-1", lambda e: received.append(e), subscriber_id="sub-1")

    event = _make_event()
    notified = broadcaster.publish(event)

    assert notified == 1
    assert len(received) == 1
    assert received[0].source_id == "src-1"


def test_broadcaster_global_subscriber():
    broadcaster = KnowledgeBroadcaster()
    received = []
    broadcaster.subscribe_all(lambda e: received.append(e), subscriber_id="global-1")

    broadcaster.publish(_make_event("src-1"))
    broadcaster.publish(_make_event("src-2"))

    assert len(received) == 2


def test_broadcaster_unsubscribe():
    broadcaster = KnowledgeBroadcaster()
    received = []
    broadcaster.subscribe("src-1", lambda e: received.append(e), subscriber_id="sub-1")
    broadcaster.unsubscribe("src-1", "sub-1")

    broadcaster.publish(_make_event())
    assert len(received) == 0


def test_broadcaster_event_history():
    broadcaster = KnowledgeBroadcaster()
    broadcaster.publish(_make_event("src-1"))
    broadcaster.publish(_make_event("src-2"))

    assert len(broadcaster.get_event_history()) == 2
    assert len(broadcaster.get_event_history("src-1")) == 1


def test_subscriber_receives_updates():
    broadcaster = KnowledgeBroadcaster()
    subscriber = KnowledgeSubscriber("agent-1", broadcaster)
    subscriber.subscribe("src-1", "Test Source")

    broadcaster.publish(_make_event("src-1"))

    updates = subscriber.get_updates()
    assert len(updates) == 1
    assert updates[0].source_id == "src-1"


def test_subscriber_custom_handler():
    broadcaster = KnowledgeBroadcaster()
    subscriber = KnowledgeSubscriber("agent-1", broadcaster)
    custom_received = []

    subscriber.subscribe("src-1", "Test", handler=lambda e: custom_received.append(e))
    broadcaster.publish(_make_event("src-1"))

    assert len(custom_received) == 1


def test_subscriber_list_subscriptions():
    broadcaster = KnowledgeBroadcaster()
    subscriber = KnowledgeSubscriber("agent-1", broadcaster)
    subscriber.subscribe("src-1", "Source 1")
    subscriber.subscribe("src-2", "Source 2")

    subs = subscriber.list_subscriptions()
    assert len(subs) == 2


def test_subscriber_unsubscribe():
    broadcaster = KnowledgeBroadcaster()
    subscriber = KnowledgeSubscriber("agent-1", broadcaster)
    subscriber.subscribe("src-1", "Test")
    subscriber.unsubscribe("src-1")

    broadcaster.publish(_make_event("src-1"))
    assert len(subscriber.get_updates("src-1")) == 0

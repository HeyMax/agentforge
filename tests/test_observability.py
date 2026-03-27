"""Tests for the observability module."""

import json

from agentforge.observability.trace import DecisionTrace, TraceRecord
from agentforge.observability.audit import AuditLogger, AuditEvent, EventType


# ─── Decision Trace Tests ───

def test_trace_start_and_complete():
    tracer = DecisionTrace()
    trace = tracer.start_trace("agent-1", "sales", "query products")
    trace.add_knowledge_query("Looked up products", ["src-1"], result="Found 3 products")
    trace.add_reasoning("Decided to recommend Enterprise plan")
    trace.add_action("Sent recommendation", result="Email sent")
    trace.complete(success=True)

    assert trace.success is True
    assert len(trace.steps) == 3
    assert trace.steps[0].step_type == "knowledge_query"
    assert trace.steps[1].step_type == "reasoning"
    assert trace.steps[2].step_type == "action"


def test_trace_query_by_agent():
    tracer = DecisionTrace()
    tracer.start_trace("agent-1", "sales", "action-1").complete()
    tracer.start_trace("agent-2", "finance", "action-2").complete()
    tracer.start_trace("agent-1", "sales", "action-3").complete()

    results = tracer.get_traces(agent_id="agent-1")
    assert len(results) == 2


def test_trace_to_dict():
    tracer = DecisionTrace()
    trace = tracer.start_trace("a1", "role", "action")
    trace.add_knowledge_query("query", ["s1"])
    trace.complete()

    d = trace.to_dict()
    assert d["agent_id"] == "a1"
    assert len(d["steps"]) == 1


def test_trace_get_by_id():
    tracer = DecisionTrace()
    trace = tracer.start_trace("a1", "r", "act")
    found = tracer.get_trace(trace.trace_id)
    assert found is trace
    assert tracer.get_trace("nonexistent") is None


# ─── Audit Logger Tests ───

def test_audit_log_and_query():
    audit = AuditLogger(enable_python_logging=False)
    audit.log(AuditEvent(
        event_type=EventType.KNOWLEDGE_ACCESS,
        actor="agent-1",
        action="read",
        target="src-1",
        result="allowed",
    ))
    audit.log(AuditEvent(
        event_type=EventType.PERMISSION_DENIED,
        actor="agent-1",
        action="read",
        target="src-2",
        result="denied",
    ))

    all_events = audit.query()
    assert len(all_events) == 2

    denied = audit.query(event_type=EventType.PERMISSION_DENIED)
    assert len(denied) == 1

    by_actor = audit.query(actor="agent-1")
    assert len(by_actor) == 2


def test_audit_convenience_methods():
    audit = AuditLogger(enable_python_logging=False)
    audit.log_knowledge_access("agent-1", "src-1", allowed=True)
    audit.log_knowledge_access("agent-1", "src-2", allowed=False)
    audit.log_approval("agent-1", "req-1", "approved", approver="mgr-1")

    assert len(audit.query()) == 3


def test_audit_count_by_type():
    audit = AuditLogger(enable_python_logging=False)
    audit.log_knowledge_access("a1", "s1", True)
    audit.log_knowledge_access("a1", "s2", True)
    audit.log_knowledge_access("a1", "s3", False)

    counts = audit.count_by_type()
    assert counts["knowledge_access"] == 2
    assert counts["permission_denied"] == 1


def test_audit_export_json():
    audit = AuditLogger(enable_python_logging=False)
    audit.log_knowledge_access("a1", "s1", True)

    exported = audit.export_json()
    data = json.loads(exported)
    assert len(data) == 1
    assert data[0]["actor"] == "a1"

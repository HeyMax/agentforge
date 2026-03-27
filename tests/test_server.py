"""Integration tests for the FastAPI REST Server."""

import pytest
from fastapi.testclient import TestClient

from agentforge.server.app import create_app, AppState


@pytest.fixture
def client():
    app = create_app(AppState())
    return TestClient(app)


# ─── Health ───

def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


# ─── Sources CRUD ───

def test_create_source(client):
    r = client.post("/api/v1/sources", json={
        "name": "Test KB",
        "source_type": "document",
        "content": {"key": "value"},
        "tags": ["test", "demo"],
    })
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == "Test KB"
    assert data["tags"] == ["test", "demo"]
    assert data["version"] == 1
    return data["source_id"]


def test_list_sources(client):
    client.post("/api/v1/sources", json={"name": "A", "content": "a", "tags": ["x"]})
    client.post("/api/v1/sources", json={"name": "B", "content": "b", "tags": ["y"]})
    r = client.get("/api/v1/sources")
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_list_sources_filter_tags(client):
    client.post("/api/v1/sources", json={"name": "A", "content": "a", "tags": ["sales"]})
    client.post("/api/v1/sources", json={"name": "B", "content": "b", "tags": ["finance"]})
    r = client.get("/api/v1/sources?tags=sales")
    assert len(r.json()) == 1
    assert r.json()[0]["name"] == "A"


def test_get_source(client):
    cr = client.post("/api/v1/sources", json={"name": "X", "content": "x"})
    sid = cr.json()["source_id"]
    r = client.get(f"/api/v1/sources/{sid}")
    assert r.status_code == 200
    assert r.json()["name"] == "X"


def test_get_source_not_found(client):
    r = client.get("/api/v1/sources/nonexistent")
    assert r.status_code == 404


def test_update_source(client):
    cr = client.post("/api/v1/sources", json={"name": "V", "content": "v1"})
    sid = cr.json()["source_id"]
    r = client.put(f"/api/v1/sources/{sid}", json={"content": "v2", "summary": "updated"})
    assert r.status_code == 200
    assert r.json()["content"] == "v2"
    assert r.json()["version"] == 2


def test_delete_source(client):
    cr = client.post("/api/v1/sources", json={"name": "D", "content": "d"})
    sid = cr.json()["source_id"]
    r = client.delete(f"/api/v1/sources/{sid}")
    assert r.status_code == 200
    assert r.json()["deleted"] is True
    assert client.get(f"/api/v1/sources/{sid}").status_code == 404


def test_version_history(client):
    cr = client.post("/api/v1/sources", json={"name": "VH", "content": "v1"})
    sid = cr.json()["source_id"]
    client.put(f"/api/v1/sources/{sid}", json={"content": "v2"})
    client.put(f"/api/v1/sources/{sid}", json={"content": "v3"})
    r = client.get(f"/api/v1/sources/{sid}/versions")
    assert len(r.json()) == 3


# ─── Policies ───

def test_get_default_policies(client):
    r = client.get("/api/v1/policies")
    assert r.status_code == 200
    assert r.json()["default_deny"] is True


def test_update_policies(client):
    r = client.put("/api/v1/policies", json={
        "roles": {
            "sales": {
                "allowed_tags": ["product"],
                "permissions": ["read"],
                "denied_tags": ["secret"],
            }
        },
        "default_deny": True,
    })
    assert r.status_code == 200
    assert "sales" in r.json()["roles"]


def test_check_permission(client):
    client.put("/api/v1/policies", json={
        "roles": {"sales": {"allowed_tags": ["product"], "permissions": ["read"], "denied_tags": []}},
        "default_deny": True,
    })
    r = client.post("/api/v1/policies/check", json={
        "role": "sales",
        "source_tags": ["product"],
        "permission": "read",
    })
    assert r.json()["allowed"] is True

    r2 = client.post("/api/v1/policies/check", json={
        "role": "sales",
        "source_tags": ["financial"],
        "permission": "read",
    })
    assert r2.json()["allowed"] is False


# ─── Agents ───

def test_create_agent(client):
    r = client.post("/api/v1/agents", json={"name": "Bot", "role": "sales"})
    assert r.status_code == 201
    assert r.json()["name"] == "Bot"
    assert r.json()["role"] == "sales"


def test_list_agents(client):
    client.post("/api/v1/agents", json={"name": "A", "role": "r1"})
    client.post("/api/v1/agents", json={"name": "B", "role": "r2"})
    r = client.get("/api/v1/agents")
    assert len(r.json()) == 2


def test_agent_query(client):
    # Setup: create source + policy + agent
    client.post("/api/v1/sources", json={"name": "Prod", "content": "data", "tags": ["product"]})
    client.post("/api/v1/sources", json={"name": "Secret", "content": "hidden", "tags": ["secret"]})
    client.put("/api/v1/policies", json={
        "roles": {"sales": {"allowed_tags": ["product"], "permissions": ["read"], "denied_tags": []}},
        "default_deny": True,
    })
    agent_r = client.post("/api/v1/agents", json={"name": "Sales", "role": "sales"})
    agent_id = agent_r.json()["agent_id"]

    # Query
    r = client.post(f"/api/v1/agents/{agent_id}/query", json={"tags": ["product"]})
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["name"] == "Prod"


def test_agent_traces(client):
    client.post("/api/v1/sources", json={"name": "S", "content": "c", "tags": ["t"]})
    client.put("/api/v1/policies", json={
        "roles": {"r": {"allowed_tags": ["t"], "permissions": ["read"], "denied_tags": []}},
        "default_deny": True,
    })
    agent_r = client.post("/api/v1/agents", json={"name": "A", "role": "r"})
    aid = agent_r.json()["agent_id"]
    client.post(f"/api/v1/agents/{aid}/query", json={"tags": ["t"]})

    r = client.get(f"/api/v1/agents/{aid}/traces")
    assert r.status_code == 200
    assert len(r.json()) >= 1


# ─── Approvals ───

def test_create_approval(client):
    r = client.post("/api/v1/approvals", json={
        "agent_id": "agent-1",
        "action_description": "Refund $500",
        "context": {"amount": 500},
        "approvers": ["manager-1"],
    })
    assert r.status_code == 201
    assert r.json()["status"] == "pending"


def test_approval_auto_approve(client):
    r = client.post("/api/v1/approvals", json={
        "agent_id": "agent-1",
        "action_description": "Small refund",
        "context": {"amount": 50},
        "auto_approve_condition": "amount < 100",
    })
    assert r.json()["status"] == "auto_approved"


def test_list_pending_approvals(client):
    client.post("/api/v1/approvals", json={
        "agent_id": "a1",
        "action_description": "Action 1",
        "approvers": ["mgr"],
    })
    client.post("/api/v1/approvals", json={
        "agent_id": "a2",
        "action_description": "Action 2",
        "approvers": ["mgr"],
    })
    r = client.get("/api/v1/approvals/pending")
    assert len(r.json()) == 2


def test_decide_approval(client):
    cr = client.post("/api/v1/approvals", json={
        "agent_id": "a1",
        "action_description": "Do thing",
        "approvers": ["mgr-1"],
    })
    rid = cr.json()["request_id"]

    r = client.put(f"/api/v1/approvals/{rid}", json={
        "approved": True,
        "approver": "mgr-1",
        "reason": "Looks good",
    })
    assert r.json()["status"] == "approved"


def test_decide_approval_reject(client):
    cr = client.post("/api/v1/approvals", json={
        "agent_id": "a1", "action_description": "Bad", "approvers": ["mgr"],
    })
    rid = cr.json()["request_id"]
    r = client.put(f"/api/v1/approvals/{rid}", json={
        "approved": False, "approver": "mgr", "reason": "No",
    })
    assert r.json()["status"] == "rejected"


def test_decide_approval_unauthorized(client):
    cr = client.post("/api/v1/approvals", json={
        "agent_id": "a1", "action_description": "X", "approvers": ["mgr-1"],
    })
    rid = cr.json()["request_id"]
    r = client.put(f"/api/v1/approvals/{rid}", json={
        "approved": True, "approver": "random-person",
    })
    assert r.status_code == 403


# ─── Audit & Stats ───

def test_audit_log(client):
    # Generate some audit events by doing agent queries
    client.post("/api/v1/sources", json={"name": "S", "content": "c", "tags": ["t"]})
    client.put("/api/v1/policies", json={
        "roles": {"r": {"allowed_tags": ["t"], "permissions": ["read"], "denied_tags": []}},
        "default_deny": True,
    })
    agent_r = client.post("/api/v1/agents", json={"name": "A", "role": "r"})
    client.post(f"/api/v1/agents/{agent_r.json()['agent_id']}/query", json={"tags": ["t"]})

    r = client.get("/api/v1/audit")
    assert r.status_code == 200
    assert len(r.json()) >= 1


def test_stats(client):
    client.post("/api/v1/sources", json={"name": "S", "content": "c"})
    client.post("/api/v1/agents", json={"name": "A", "role": "r"})
    r = client.get("/api/v1/stats")
    assert r.status_code == 200
    data = r.json()
    assert data["registry"]["total_sources"] == 1
    assert data["agents_count"] == 1

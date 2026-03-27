"""Tests for the Web Dashboard serving."""

import pytest
from fastapi.testclient import TestClient

from agentforge.server.app import create_app, AppState


@pytest.fixture
def client():
    app = create_app(AppState())
    return TestClient(app)


def test_dashboard_root(client):
    """Test that / serves the dashboard HTML."""
    r = client.get("/")
    assert r.status_code == 200
    assert "AgentForge Dashboard" in r.text
    assert "text/html" in r.headers["content-type"]


def test_dashboard_has_nav(client):
    """Test that dashboard contains navigation elements."""
    r = client.get("/")
    assert "Knowledge" in r.text
    assert "Permissions" in r.text
    assert "Approvals" in r.text
    assert "Audit Log" in r.text
    assert "Agents" in r.text


def test_dashboard_has_api_calls(client):
    """Test that dashboard JS makes API calls."""
    r = client.get("/")
    assert "/api/v1" in r.text
    assert "fetch" in r.text


def test_static_file_served(client):
    """Test that static files are accessible."""
    r = client.get("/static/index.html")
    assert r.status_code == 200
    assert "AgentForge Dashboard" in r.text

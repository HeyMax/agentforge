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
    assert "AgentForge" in r.text
    assert "text/html" in r.headers["content-type"]


def test_dashboard_has_nav(client):
    """Test that dashboard contains Chinese navigation elements."""
    r = client.get("/")
    assert "知识管理" in r.text
    assert "权限策略" in r.text
    assert "审批中心" in r.text
    assert "审计日志" in r.text
    assert "Agent管理" in r.text


def test_dashboard_has_api_calls(client):
    """Test that dashboard JS makes API calls."""
    r = client.get("/")
    assert "/api/v1" in r.text
    assert "fetch" in r.text


def test_static_file_served(client):
    """Test that static files are accessible."""
    r = client.get("/static/index.html")
    assert r.status_code == 200
    assert "AgentForge" in r.text

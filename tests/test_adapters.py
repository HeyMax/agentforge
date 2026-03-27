"""Tests for the LangChain and Dify adapters."""

import json
from unittest.mock import MagicMock, patch

from agentforge import (
    KnowledgeRegistry, KnowledgeSource, SourceType,
    AccessPolicy, PermissionEnforcer, ForgeAgent,
)
from agentforge.permissions.policy import AccessRule, Permission


def _setup_agent():
    """Create a fully configured ForgeAgent for testing."""
    registry = KnowledgeRegistry()
    registry.register(KnowledgeSource(
        name="Products", source_type=SourceType.DOCUMENT,
        content={"items": ["Widget A", "Widget B"]},
        tags=["product", "sales"],
    ))
    registry.register(KnowledgeSource(
        name="Financials", source_type=SourceType.DOCUMENT,
        content={"revenue": 1000000},
        tags=["financial", "secret"],
    ))
    policy = AccessPolicy()
    policy.add_role("sales", AccessRule(
        allowed_tags=["product", "sales"],
        permissions=[Permission.READ],
    ))
    enforcer = PermissionEnforcer(policy)
    return ForgeAgent(name="Test", role="sales", registry=registry, enforcer=enforcer)


# ─── LangChain Tool Tests ───

def test_langchain_knowledge_tool():
    """Test LangChain knowledge tool queries and respects permissions."""
    from agentforge.adapters.langchain_tool import AgentForgeKnowledgeTool, HAS_LANGCHAIN
    if not HAS_LANGCHAIN:
        return  # Skip if langchain not installed

    agent = _setup_agent()
    tool = AgentForgeKnowledgeTool(forge_agent=agent)

    # Query accessible knowledge
    result = tool._run(query="products", tags="product")
    assert "Products" in result
    assert "Widget A" in result

    # Query inaccessible knowledge - should return nothing for financial
    result2 = tool._run(query="financials", tags="financial")
    assert "No accessible knowledge" in result2


def test_langchain_knowledge_tool_no_tags():
    """Test LangChain tool with no tag filter."""
    from agentforge.adapters.langchain_tool import AgentForgeKnowledgeTool, HAS_LANGCHAIN
    if not HAS_LANGCHAIN:
        return

    agent = _setup_agent()
    tool = AgentForgeKnowledgeTool(forge_agent=agent)
    result = tool._run(query="everything")
    assert "Products" in result  # Sales can access products


def test_langchain_approval_tool():
    """Test LangChain approval tool."""
    from agentforge.adapters.langchain_tool import AgentForgeApprovalTool, HAS_LANGCHAIN
    if not HAS_LANGCHAIN:
        return

    agent = _setup_agent()
    tool = AgentForgeApprovalTool(forge_agent=agent, approvers=["mgr-1"])
    result = tool._run(action="Refund $100", context='{"amount": 100}')
    assert "Approval request created" in result
    assert "pending" in result


# ─── Dify Plugin Tests ───

def test_dify_plugin_spec():
    """Test Dify plugin spec generation."""
    from agentforge.adapters.dify_plugin import generate_dify_plugin_spec

    spec = generate_dify_plugin_spec(base_url="http://my-server:8000")
    assert spec["openapi"] == "3.0.0"
    assert "http://my-server:8000" in spec["servers"][0]["url"]
    assert "/api/v1/agents/{agent_id}/query" in spec["paths"]
    assert "/api/v1/sources" in spec["paths"]
    assert "/api/v1/approvals" in spec["paths"]


def test_dify_client_list_sources():
    """Test Dify client HTTP calls (mocked)."""
    from agentforge.adapters.dify_plugin import DifyAgentForgeClient

    client = DifyAgentForgeClient("http://localhost:8000")

    mock_response = MagicMock()
    mock_response.json.return_value = [{"name": "Test", "source_id": "1"}]
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.Client") as MockClient:
        mock_httpx = MagicMock()
        mock_httpx.request.return_value = mock_response
        mock_httpx.__enter__ = MagicMock(return_value=mock_httpx)
        mock_httpx.__exit__ = MagicMock(return_value=False)
        MockClient.return_value = mock_httpx

        result = client.list_sources(tags=["product"])
        assert len(result) == 1
        assert result[0]["name"] == "Test"


def test_dify_client_query_knowledge():
    """Test Dify client knowledge query (mocked)."""
    from agentforge.adapters.dify_plugin import DifyAgentForgeClient

    client = DifyAgentForgeClient("http://localhost:8000")

    mock_response = MagicMock()
    mock_response.json.return_value = [{"name": "Product", "content": "data"}]
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.Client") as MockClient:
        mock_httpx = MagicMock()
        mock_httpx.request.return_value = mock_response
        mock_httpx.__enter__ = MagicMock(return_value=mock_httpx)
        mock_httpx.__exit__ = MagicMock(return_value=False)
        MockClient.return_value = mock_httpx

        result = client.query_knowledge("agent-1", tags=["product"])
        assert len(result) == 1

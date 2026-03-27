"""Dify plugin adapter for AgentForge.

Generates Dify-compatible plugin specifications and provides an HTTP
client that connects to the AgentForge FastAPI server.

Usage:
    # Generate Dify plugin spec
    from agentforge.adapters.dify_plugin import generate_dify_plugin_spec
    spec = generate_dify_plugin_spec(base_url="http://localhost:8000")

    # Use the HTTP client
    from agentforge.adapters.dify_plugin import DifyAgentForgeClient
    client = DifyAgentForgeClient(base_url="http://localhost:8000")
    results = client.query_knowledge(agent_id="...", tags=["product"])
"""

from __future__ import annotations

import json
from typing import Any


def generate_dify_plugin_spec(
    base_url: str = "http://localhost:8000",
    name: str = "AgentForge Knowledge",
    description: str = "Query enterprise knowledge base with permission-controlled access",
) -> dict[str, Any]:
    """Generate a Dify-compatible tool plugin specification.

    Returns a dict that can be used as a Dify custom tool definition.
    """
    return {
        "openapi": "3.0.0",
        "info": {
            "title": name,
            "description": description,
            "version": "0.2.0",
        },
        "servers": [{"url": base_url}],
        "paths": {
            "/api/v1/agents/{agent_id}/query": {
                "post": {
                    "operationId": "queryKnowledge",
                    "summary": "Query knowledge through an agent with permission enforcement",
                    "parameters": [
                        {
                            "name": "agent_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "string"},
                            "description": "The agent ID to query through",
                        }
                    ],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "tags": {
                                            "type": "array",
                                            "items": {"type": "string"},
                                            "description": "Tags to filter knowledge sources",
                                        },
                                        "source_id": {
                                            "type": "string",
                                            "description": "Specific source ID to query",
                                        },
                                    },
                                }
                            }
                        },
                    },
                    "responses": {
                        "200": {
                            "description": "List of accessible knowledge sources",
                            "content": {
                                "application/json": {
                                    "schema": {
                                        "type": "array",
                                        "items": {
                                            "type": "object",
                                            "properties": {
                                                "source_id": {"type": "string"},
                                                "name": {"type": "string"},
                                                "content": {},
                                                "tags": {
                                                    "type": "array",
                                                    "items": {"type": "string"},
                                                },
                                            },
                                        },
                                    }
                                }
                            },
                        }
                    },
                }
            },
            "/api/v1/sources": {
                "get": {
                    "operationId": "listSources",
                    "summary": "List all knowledge sources",
                    "parameters": [
                        {
                            "name": "tags",
                            "in": "query",
                            "schema": {"type": "string"},
                            "description": "Comma-separated tags to filter",
                        }
                    ],
                    "responses": {
                        "200": {"description": "List of knowledge sources"}
                    },
                }
            },
            "/api/v1/approvals": {
                "post": {
                    "operationId": "createApproval",
                    "summary": "Create an approval request",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "required": ["agent_id", "action_description"],
                                    "properties": {
                                        "agent_id": {"type": "string"},
                                        "action_description": {"type": "string"},
                                        "context": {"type": "object"},
                                        "approvers": {
                                            "type": "array",
                                            "items": {"type": "string"},
                                        },
                                    },
                                }
                            }
                        },
                    },
                    "responses": {
                        "201": {"description": "Approval request created"}
                    },
                }
            },
        },
    }


class DifyAgentForgeClient:
    """HTTP client for Dify to interact with AgentForge API.

    Simple wrapper around the AgentForge REST API for use in Dify workflows.

    Example:
        >>> client = DifyAgentForgeClient("http://localhost:8000")
        >>> sources = client.list_sources(tags=["product"])
    """

    def __init__(self, base_url: str = "http://localhost:8000") -> None:
        self.base_url = base_url.rstrip("/")

    def _request(self, method: str, path: str, **kwargs) -> Any:
        """Make an HTTP request to the AgentForge API."""
        try:
            import httpx
        except ImportError:
            raise ImportError("DifyAgentForgeClient requires httpx: pip install httpx")

        url = f"{self.base_url}{path}"
        with httpx.Client() as client:
            response = client.request(method, url, **kwargs)
            response.raise_for_status()
            return response.json()

    def list_sources(self, tags: list[str] | None = None) -> list[dict]:
        """List knowledge sources."""
        params = {}
        if tags:
            params["tags"] = ",".join(tags)
        return self._request("GET", "/api/v1/sources", params=params)

    def query_knowledge(self, agent_id: str, tags: list[str] | None = None) -> list[dict]:
        """Query knowledge through an agent."""
        return self._request(
            "POST",
            f"/api/v1/agents/{agent_id}/query",
            json={"tags": tags},
        )

    def create_approval(
        self, agent_id: str, action: str, context: dict | None = None, approvers: list[str] | None = None
    ) -> dict:
        """Create an approval request."""
        return self._request(
            "POST",
            "/api/v1/approvals",
            json={
                "agent_id": agent_id,
                "action_description": action,
                "context": context or {},
                "approvers": approvers or [],
            },
        )

    def get_stats(self) -> dict:
        """Get system statistics."""
        return self._request("GET", "/api/v1/stats")

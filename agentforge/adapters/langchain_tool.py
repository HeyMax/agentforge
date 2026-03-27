"""LangChain tool adapter for AgentForge knowledge queries.

Allows LangChain agents to query the AgentForge knowledge registry
with automatic permission enforcement and audit logging.

Requires: pip install agentforge[langchain]

Usage:
    from agentforge.adapters.langchain_tool import AgentForgeKnowledgeTool

    tool = AgentForgeKnowledgeTool(
        forge_agent=my_forge_agent,
        description="Query company product knowledge base",
    )
    # Use with any LangChain agent
    agent = create_react_agent(llm, [tool], prompt)
"""

from __future__ import annotations

from typing import Any, Type

try:
    from langchain_core.tools import BaseTool
    from pydantic import BaseModel, Field

    HAS_LANGCHAIN = True
except ImportError:
    HAS_LANGCHAIN = False
    # Provide stub for type checking when langchain is not installed
    BaseTool = object  # type: ignore
    BaseModel = object  # type: ignore

from agentforge.agent.base import ForgeAgent


def _check_langchain():
    if not HAS_LANGCHAIN:
        raise ImportError(
            "LangChain adapter requires langchain-core. "
            "Install with: pip install agentforge[langchain]"
        )


class AgentForgeQueryInput(BaseModel if HAS_LANGCHAIN else object):
    """Input schema for AgentForge knowledge query tool."""
    if HAS_LANGCHAIN:
        query: str = Field(description="The knowledge query or topic to search for")
        tags: str = Field(
            default="",
            description="Comma-separated tags to filter knowledge sources (e.g. 'product,sales')",
        )


class AgentForgeKnowledgeTool(BaseTool if HAS_LANGCHAIN else object):
    """LangChain tool that queries the AgentForge knowledge registry.

    This tool wraps a ForgeAgent's knowledge query capabilities,
    making them available to any LangChain agent. All queries go
    through AgentForge's permission enforcement and audit logging.

    Example:
        >>> from agentforge import ForgeAgent, KnowledgeRegistry, PermissionEnforcer
        >>> agent = ForgeAgent(name="Sales", role="sales", registry=registry, enforcer=enforcer)
        >>> tool = AgentForgeKnowledgeTool(forge_agent=agent)
        >>> result = tool.invoke({"query": "product pricing", "tags": "product"})
    """

    name: str = "agentforge_knowledge"
    description: str = "Query enterprise knowledge base with permission-controlled access"

    def __init__(
        self,
        forge_agent: ForgeAgent,
        name: str = "agentforge_knowledge",
        description: str = "Query enterprise knowledge base with permission-controlled access",
        **kwargs,
    ):
        _check_langchain()
        super().__init__(name=name, description=description, **kwargs)
        self._forge_agent = forge_agent

    @property
    def args_schema(self) -> Type:
        return AgentForgeQueryInput

    def _run(self, query: str = "", tags: str = "", **kwargs) -> str:
        """Execute the knowledge query."""
        tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else None
        sources = self._forge_agent.query_knowledge(
            tags=tag_list,
            action_description=f"langchain_query: {query}",
        )

        if not sources:
            return "No accessible knowledge found for the given query/tags."

        results = []
        for source in sources:
            results.append(
                f"[{source.name}] (tags: {', '.join(source.tags)})\n"
                f"{_format_content(source.content)}"
            )
        return "\n---\n".join(results)

    async def _arun(self, query: str = "", tags: str = "", **kwargs) -> str:
        """Async execution (delegates to sync for now)."""
        return self._run(query=query, tags=tags, **kwargs)


class AgentForgeApprovalTool(BaseTool if HAS_LANGCHAIN else object):
    """LangChain tool that creates approval requests through AgentForge.

    Example:
        >>> tool = AgentForgeApprovalTool(forge_agent=agent, approvers=["manager-1"])
        >>> result = tool.invoke({"action": "Refund $500 to customer", "context": '{"amount": 500}'})
    """

    name: str = "agentforge_approval"
    description: str = "Request human approval for an action"

    def __init__(
        self,
        forge_agent: ForgeAgent,
        approvers: list[str] | None = None,
        **kwargs,
    ):
        _check_langchain()
        super().__init__(**kwargs)
        self._forge_agent = forge_agent
        self._approvers = approvers or []

    def _run(self, action: str = "", context: str = "", **kwargs) -> str:
        """Create an approval request."""
        import json
        from agentforge.approval.node import ApprovalNode

        ctx = {}
        if context:
            try:
                ctx = json.loads(context)
            except json.JSONDecodeError:
                ctx = {"raw": context}

        node = ApprovalNode(
            name="langchain-approval",
            required_approvers=self._approvers,
        )
        request = self._forge_agent.request_approval(node, action, ctx)
        return f"Approval request created: {request.request_id} (status: {request.status.value})"

    async def _arun(self, action: str = "", context: str = "", **kwargs) -> str:
        return self._run(action=action, context=context, **kwargs)


def _format_content(content: Any) -> str:
    """Format knowledge content for LLM consumption."""
    if isinstance(content, dict):
        import json
        return json.dumps(content, ensure_ascii=False, indent=2)
    return str(content)

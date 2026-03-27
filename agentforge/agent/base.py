"""ForgeAgent - base class for knowledge-aware, permission-controlled agents."""

from __future__ import annotations

import uuid
from typing import Any

from agentforge.registry.center import KnowledgeRegistry
from agentforge.registry.source import KnowledgeSource
from agentforge.permissions.enforcer import PermissionEnforcer
from agentforge.permissions.policy import Permission
from agentforge.sync.broadcaster import KnowledgeBroadcaster
from agentforge.sync.subscriber import KnowledgeSubscriber
from agentforge.approval.node import ApprovalNode, ApprovalRequest, ApprovalStatus
from agentforge.observability.trace import DecisionTrace, TraceRecord
from agentforge.observability.audit import AuditLogger


class ForgeAgent:
    """Base class for agents in the AgentForge ecosystem.

    Provides unified access to:
    - Knowledge registry (with automatic permission enforcement)
    - Knowledge sync (subscribe to changes)
    - Approval workflows (request human approval)
    - Decision tracing (full observability)

    Example:
        >>> agent = ForgeAgent(
        ...     name="Sales Assistant",
        ...     role="sales",
        ...     registry=registry,
        ...     enforcer=enforcer,
        ... )
        >>> results = agent.query_knowledge(tags=["product"])
        >>> # Automatically checks permissions, logs audit trail, records trace
    """

    def __init__(
        self,
        name: str,
        role: str,
        registry: KnowledgeRegistry,
        enforcer: PermissionEnforcer,
        broadcaster: KnowledgeBroadcaster | None = None,
        tracer: DecisionTrace | None = None,
        audit: AuditLogger | None = None,
        agent_id: str | None = None,
    ) -> None:
        self.agent_id = agent_id or str(uuid.uuid4())
        self.name = name
        self.role = role
        self._registry = registry
        self._enforcer = enforcer
        self._broadcaster = broadcaster
        self._tracer = tracer or DecisionTrace()
        self._audit = audit or AuditLogger(enable_python_logging=False)
        self._subscriber: KnowledgeSubscriber | None = None

        if broadcaster:
            self._subscriber = KnowledgeSubscriber(self.agent_id, broadcaster)

    @property
    def registry(self) -> KnowledgeRegistry:
        return self._registry

    @property
    def tracer(self) -> DecisionTrace:
        return self._tracer

    @property
    def audit(self) -> AuditLogger:
        return self._audit

    def query_knowledge(
        self,
        tags: list[str] | None = None,
        source_id: str | None = None,
        action_description: str = "knowledge_query",
    ) -> list[KnowledgeSource]:
        """Query knowledge with automatic permission checking and auditing.

        Args:
            tags: Filter by tags.
            source_id: Get a specific source by ID.
            action_description: Description for the trace record.

        Returns:
            List of accessible knowledge sources.
        """
        trace = self._tracer.start_trace(self.agent_id, self.role, action_description)

        # Get candidate sources
        if source_id:
            source = self._registry.get(source_id)
            candidates = [source] if source else []
        elif tags:
            candidates = self._registry.query_by_tags(tags)
        else:
            candidates = self._registry.list_all()

        # Filter by permissions
        accessible: list[KnowledgeSource] = []
        for source in candidates:
            allowed, reason = self._enforcer.check(
                self.agent_id, self.role, source, Permission.READ
            )
            self._audit.log_knowledge_access(self.agent_id, source.source_id, allowed)

            if allowed:
                accessible.append(source)
                trace.add_knowledge_query(
                    f"Accessed '{source.name}'",
                    source_ids=[source.source_id],
                    result=source.content,
                )
            else:
                trace.add_knowledge_query(
                    f"Denied access to '{source.name}': {reason}",
                    source_ids=[source.source_id],
                )

        trace.complete(success=True)
        return accessible

    def subscribe_to(self, source_id: str, source_name: str = "") -> bool:
        """Subscribe to knowledge source changes."""
        if self._subscriber is None:
            return False
        self._subscriber.subscribe(source_id, source_name)
        return True

    def get_updates(self) -> list[Any]:
        """Get received knowledge update events."""
        if self._subscriber is None:
            return []
        return self._subscriber.get_updates()

    def request_approval(
        self,
        node: ApprovalNode,
        action: str,
        context: dict[str, Any] | None = None,
    ) -> ApprovalRequest:
        """Request human approval for an action.

        Args:
            node: The approval node to use.
            action: Description of what needs approval.
            context: Additional context for the approver.

        Returns:
            The approval request (may be auto-approved).
        """
        request = node.create_request(self.agent_id, action, context)

        self._audit.log_approval(
            self.agent_id,
            request.request_id,
            request.status.value,
        )

        return request

    def get_traces(self) -> list[TraceRecord]:
        """Get all decision traces for this agent."""
        return self._tracer.get_traces(agent_id=self.agent_id)

    def __repr__(self) -> str:
        return f"ForgeAgent(name='{self.name}', role='{self.role}', id='{self.agent_id[:8]}...')"

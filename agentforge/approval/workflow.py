"""Approval workflow - chains multiple approval nodes into a process."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from agentforge.approval.node import ApprovalNode, ApprovalRequest, ApprovalStatus

logger = logging.getLogger(__name__)


@dataclass
class WorkflowInstance:
    """A running instance of an approval workflow."""

    workflow_name: str
    agent_id: str
    action_description: str
    context: dict[str, Any]
    node_requests: list[tuple[ApprovalNode, ApprovalRequest]] = field(default_factory=list)
    current_step: int = 0
    completed: bool = False
    final_status: ApprovalStatus | None = None

    @property
    def current_node(self) -> tuple[ApprovalNode, ApprovalRequest] | None:
        if self.current_step < len(self.node_requests):
            return self.node_requests[self.current_step]
        return None

    @property
    def is_approved(self) -> bool:
        return self.final_status in (ApprovalStatus.APPROVED, ApprovalStatus.AUTO_APPROVED)

    def to_dict(self) -> dict[str, Any]:
        return {
            "workflow_name": self.workflow_name,
            "agent_id": self.agent_id,
            "action": self.action_description,
            "current_step": self.current_step,
            "total_steps": len(self.node_requests),
            "completed": self.completed,
            "final_status": self.final_status.value if self.final_status else None,
            "steps": [
                {
                    "node": node.name,
                    "status": req.status.value,
                    "approver": req.approver,
                }
                for node, req in self.node_requests
            ],
        }


class ApprovalWorkflow:
    """Chains multiple approval nodes into a sequential workflow.

    Example:
        >>> workflow = ApprovalWorkflow("expense-approval")
        >>> workflow.add_node(ApprovalNode("manager", required_approvers=["mgr-1"]))
        >>> workflow.add_node(ApprovalNode("finance", required_approvers=["fin-1"]))
        >>> instance = workflow.start("agent-1", "Approve $5000 expense")
        >>> # Process approvals step by step...
    """

    def __init__(self, name: str) -> None:
        self.name = name
        self._nodes: list[ApprovalNode] = []
        self._instances: dict[str, WorkflowInstance] = {}

    def add_node(self, node: ApprovalNode) -> None:
        """Add an approval node to the workflow chain."""
        self._nodes.append(node)

    def start(
        self,
        agent_id: str,
        action_description: str,
        context: dict[str, Any] | None = None,
    ) -> WorkflowInstance:
        """Start a new workflow instance.

        Creates approval requests for all nodes. Auto-approvable nodes
        are processed immediately.
        """
        ctx = context or {}
        instance = WorkflowInstance(
            workflow_name=self.name,
            agent_id=agent_id,
            action_description=action_description,
            context=ctx,
        )

        # Create requests for all nodes
        for node in self._nodes:
            request = node.create_request(agent_id, action_description, ctx)
            instance.node_requests.append((node, request))

        # Auto-advance past any auto-approved nodes
        self._advance(instance)

        # Store instance
        instance_id = instance.node_requests[0][1].request_id if instance.node_requests else ""
        self._instances[instance_id] = instance

        logger.info(
            "Workflow '%s' started for agent '%s': %s (step %d/%d)",
            self.name, agent_id, action_description,
            instance.current_step + 1, len(instance.node_requests),
        )
        return instance

    def decide(
        self,
        instance: WorkflowInstance,
        approved: bool,
        approver: str,
        reason: str = "",
    ) -> WorkflowInstance:
        """Submit a decision for the current approval step.

        If approved, advances to the next step. If all steps are approved,
        the workflow completes successfully.
        """
        if instance.completed:
            return instance

        current = instance.current_node
        if current is None:
            return instance

        node, request = current
        node.process_decision(request, approved, approver, reason)

        if request.status == ApprovalStatus.REJECTED:
            instance.completed = True
            instance.final_status = ApprovalStatus.REJECTED
            logger.info(
                "Workflow '%s' rejected at step '%s' by '%s'",
                self.name, node.name, approver,
            )
        elif request.status in (ApprovalStatus.APPROVED, ApprovalStatus.AUTO_APPROVED):
            instance.current_step += 1
            self._advance(instance)

        return instance

    def get_pending_requests(self) -> list[tuple[WorkflowInstance, ApprovalNode, ApprovalRequest]]:
        """Get all currently pending approval requests across all instances."""
        pending = []
        for instance in self._instances.values():
            if instance.completed:
                continue
            current = instance.current_node
            if current and current[1].status == ApprovalStatus.PENDING:
                pending.append((instance, current[0], current[1]))
        return pending

    def _advance(self, instance: WorkflowInstance) -> None:
        """Advance past any auto-approved steps."""
        while instance.current_step < len(instance.node_requests):
            _, request = instance.node_requests[instance.current_step]
            if request.status in (ApprovalStatus.APPROVED, ApprovalStatus.AUTO_APPROVED):
                instance.current_step += 1
            else:
                break

        if instance.current_step >= len(instance.node_requests):
            instance.completed = True
            instance.final_status = ApprovalStatus.APPROVED
            logger.info("Workflow '%s' fully approved", self.name)

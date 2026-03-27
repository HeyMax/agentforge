"""Approval node - defines a single human approval checkpoint."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class ApprovalStatus(str, Enum):
    """Status of an approval request."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    TIMEOUT = "timeout"
    AUTO_APPROVED = "auto_approved"


@dataclass
class ApprovalRequest:
    """A request for human approval."""

    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    agent_id: str = ""
    action_description: str = ""
    context: dict[str, Any] = field(default_factory=dict)
    status: ApprovalStatus = ApprovalStatus.PENDING
    approver: str = ""
    decision_reason: str = ""
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    decided_at: datetime | None = None

    def approve(self, approver: str, reason: str = "") -> None:
        """Mark this request as approved."""
        self.status = ApprovalStatus.APPROVED
        self.approver = approver
        self.decision_reason = reason
        self.decided_at = datetime.now(timezone.utc)

    def reject(self, approver: str, reason: str = "") -> None:
        """Mark this request as rejected."""
        self.status = ApprovalStatus.REJECTED
        self.approver = approver
        self.decision_reason = reason
        self.decided_at = datetime.now(timezone.utc)

    def to_dict(self) -> dict[str, Any]:
        return {
            "request_id": self.request_id,
            "agent_id": self.agent_id,
            "action_description": self.action_description,
            "context": self.context,
            "status": self.status.value,
            "approver": self.approver,
            "decision_reason": self.decision_reason,
            "created_at": self.created_at.isoformat(),
            "decided_at": self.decided_at.isoformat() if self.decided_at else None,
        }


@dataclass
class ApprovalNode:
    """A single approval checkpoint in a workflow.

    Attributes:
        name: Name of this approval step.
        required_approvers: List of authorized approver IDs.
        auto_approve_condition: Optional callable that returns True to auto-approve.
        timeout_seconds: Seconds before timeout (0 = no timeout).
        timeout_action: What to do on timeout.
    """

    name: str
    required_approvers: list[str] = field(default_factory=list)
    auto_approve_condition: Any = None  # Callable[[ApprovalRequest], bool] | None
    timeout_seconds: int = 0
    timeout_action: ApprovalStatus = ApprovalStatus.TIMEOUT

    def create_request(
        self, agent_id: str, action: str, context: dict[str, Any] | None = None
    ) -> ApprovalRequest:
        """Create an approval request for this node."""
        request = ApprovalRequest(
            agent_id=agent_id,
            action_description=action,
            context=context or {},
        )

        # Check auto-approve condition
        if self.auto_approve_condition and callable(self.auto_approve_condition):
            if self.auto_approve_condition(request):
                request.status = ApprovalStatus.AUTO_APPROVED
                request.approver = "system"
                request.decision_reason = "Auto-approved by policy"
                request.decided_at = datetime.now(timezone.utc)

        return request

    def process_decision(
        self, request: ApprovalRequest, approved: bool, approver: str, reason: str = ""
    ) -> ApprovalRequest:
        """Process a human decision on an approval request."""
        if request.status != ApprovalStatus.PENDING:
            return request

        if self.required_approvers and approver not in self.required_approvers:
            return request  # Unauthorized approver

        if approved:
            request.approve(approver, reason)
        else:
            request.reject(approver, reason)

        return request

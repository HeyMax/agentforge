"""Approval workflow routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from agentforge.approval.node import ApprovalNode, ApprovalStatus
from agentforge.server.app import get_state
from agentforge.server.schemas import (
    ApprovalCreateRequest, ApprovalDecisionRequest, ApprovalResponse,
)

router = APIRouter(tags=["Approvals"])


def _request_to_response(req) -> dict:
    return {
        "request_id": req.request_id,
        "agent_id": req.agent_id,
        "action_description": req.action_description,
        "context": req.context,
        "status": req.status.value,
        "approver": req.approver,
        "decision_reason": req.decision_reason,
        "created_at": req.created_at.isoformat(),
        "decided_at": req.decided_at.isoformat() if req.decided_at else None,
    }


@router.post("/approvals", response_model=ApprovalResponse, status_code=201)
def create_approval(request: Request, body: ApprovalCreateRequest):
    """Create a new approval request."""
    state = get_state(request)

    # Build auto-approve condition from expression string
    auto_condition = None
    if body.auto_approve_condition:
        expr = body.auto_approve_condition
        auto_condition = lambda req, _expr=expr: eval(  # noqa: E731
            _expr, {"__builtins__": {}}, req.context
        )

    node = ApprovalNode(
        name=f"approval-{body.agent_id}",
        required_approvers=body.approvers,
        auto_approve_condition=auto_condition,
    )

    approval_request = node.create_request(
        body.agent_id,
        body.action_description,
        body.context,
    )

    # Store node and request
    state.approval_nodes[approval_request.request_id] = node
    state.approval_requests[approval_request.request_id] = approval_request

    # Log to audit
    state.audit.log_approval(
        body.agent_id, approval_request.request_id, approval_request.status.value
    )

    return _request_to_response(approval_request)


@router.get("/approvals/pending", response_model=list[ApprovalResponse])
def list_pending_approvals(request: Request):
    """List all pending approval requests."""
    state = get_state(request)
    pending = [
        _request_to_response(req)
        for req in state.approval_requests.values()
        if req.status == ApprovalStatus.PENDING
    ]
    return pending


@router.get("/approvals/{request_id}", response_model=ApprovalResponse)
def get_approval(request: Request, request_id: str):
    """Get an approval request by ID."""
    state = get_state(request)
    approval_req = state.approval_requests.get(request_id)
    if approval_req is None:
        raise HTTPException(404, "Approval request not found")
    return _request_to_response(approval_req)


@router.put("/approvals/{request_id}", response_model=ApprovalResponse)
def decide_approval(request: Request, request_id: str, body: ApprovalDecisionRequest):
    """Submit a decision (approve/reject) for an approval request."""
    state = get_state(request)
    approval_req = state.approval_requests.get(request_id)
    if approval_req is None:
        raise HTTPException(404, "Approval request not found")

    if approval_req.status != ApprovalStatus.PENDING:
        raise HTTPException(400, f"Request already decided: {approval_req.status.value}")

    node = state.approval_nodes.get(request_id)
    if node:
        node.process_decision(approval_req, body.approved, body.approver, body.reason)

    # If approver wasn't authorized, status stays PENDING
    if approval_req.status == ApprovalStatus.PENDING and node and node.required_approvers:
        raise HTTPException(403, f"Approver '{body.approver}' is not authorized. Required: {node.required_approvers}")

    state.audit.log_approval(
        approval_req.agent_id,
        request_id,
        approval_req.status.value,
        approver=body.approver,
    )

    return _request_to_response(approval_req)

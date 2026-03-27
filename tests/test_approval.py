"""Tests for the approval workflow module."""

from agentforge.approval.node import ApprovalNode, ApprovalRequest, ApprovalStatus
from agentforge.approval.workflow import ApprovalWorkflow


def test_approval_node_creates_pending_request():
    node = ApprovalNode(name="review", required_approvers=["mgr-1"])
    request = node.create_request("agent-1", "Do something")
    assert request.status == ApprovalStatus.PENDING
    assert request.agent_id == "agent-1"


def test_approval_node_auto_approve():
    node = ApprovalNode(
        name="auto-check",
        auto_approve_condition=lambda req: req.context.get("amount", 0) < 100,
    )
    request = node.create_request("agent-1", "Small refund", {"amount": 50})
    assert request.status == ApprovalStatus.AUTO_APPROVED


def test_approval_node_no_auto_approve():
    node = ApprovalNode(
        name="auto-check",
        auto_approve_condition=lambda req: req.context.get("amount", 0) < 100,
    )
    request = node.create_request("agent-1", "Big refund", {"amount": 5000})
    assert request.status == ApprovalStatus.PENDING


def test_approval_node_process_decision():
    node = ApprovalNode(name="review", required_approvers=["mgr-1"])
    request = node.create_request("agent-1", "Action")
    node.process_decision(request, approved=True, approver="mgr-1", reason="OK")
    assert request.status == ApprovalStatus.APPROVED
    assert request.approver == "mgr-1"


def test_approval_node_reject():
    node = ApprovalNode(name="review", required_approvers=["mgr-1"])
    request = node.create_request("agent-1", "Action")
    node.process_decision(request, approved=False, approver="mgr-1", reason="Not valid")
    assert request.status == ApprovalStatus.REJECTED


def test_approval_node_unauthorized_approver():
    node = ApprovalNode(name="review", required_approvers=["mgr-1"])
    request = node.create_request("agent-1", "Action")
    node.process_decision(request, approved=True, approver="random-person")
    assert request.status == ApprovalStatus.PENDING  # Unchanged


def test_workflow_single_node():
    workflow = ApprovalWorkflow("simple")
    workflow.add_node(ApprovalNode(name="review", required_approvers=["mgr-1"]))

    instance = workflow.start("agent-1", "Do something")
    assert not instance.completed

    workflow.decide(instance, approved=True, approver="mgr-1")
    assert instance.completed
    assert instance.is_approved


def test_workflow_multi_node():
    workflow = ApprovalWorkflow("multi")
    workflow.add_node(ApprovalNode(name="step1", required_approvers=["a1"]))
    workflow.add_node(ApprovalNode(name="step2", required_approvers=["a2"]))

    instance = workflow.start("agent-1", "Multi-step")
    assert instance.current_step == 0

    workflow.decide(instance, approved=True, approver="a1")
    assert instance.current_step == 1
    assert not instance.completed

    workflow.decide(instance, approved=True, approver="a2")
    assert instance.completed
    assert instance.is_approved


def test_workflow_rejection_stops():
    workflow = ApprovalWorkflow("rejectable")
    workflow.add_node(ApprovalNode(name="step1", required_approvers=["a1"]))
    workflow.add_node(ApprovalNode(name="step2", required_approvers=["a2"]))

    instance = workflow.start("agent-1", "Will be rejected")
    workflow.decide(instance, approved=False, approver="a1", reason="No")

    assert instance.completed
    assert instance.final_status == ApprovalStatus.REJECTED


def test_workflow_auto_approve_skips():
    workflow = ApprovalWorkflow("auto")
    workflow.add_node(ApprovalNode(
        name="auto",
        auto_approve_condition=lambda req: True,
    ))
    workflow.add_node(ApprovalNode(name="manual", required_approvers=["mgr"]))

    instance = workflow.start("agent-1", "Action", {"amount": 10})
    # Auto-approve should skip first node
    assert instance.current_step == 1

    workflow.decide(instance, approved=True, approver="mgr")
    assert instance.completed


def test_workflow_pending_requests():
    workflow = ApprovalWorkflow("pending-test")
    workflow.add_node(ApprovalNode(name="review", required_approvers=["mgr"]))
    workflow.start("a1", "Action 1")
    workflow.start("a2", "Action 2")

    pending = workflow.get_pending_requests()
    assert len(pending) == 2

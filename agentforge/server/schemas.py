"""Pydantic request/response schemas for the REST API."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# ─── Knowledge Source ───

class SourceCreate(BaseModel):
    name: str = Field(..., description="Human-readable name")
    source_type: str = Field("document", description="Type: document, api, database, custom")
    content: Any = Field(..., description="Knowledge content")
    tags: list[str] = Field(default_factory=list, description="Categorization tags")
    metadata: dict[str, Any] = Field(default_factory=dict)


class SourceUpdate(BaseModel):
    content: Any = Field(..., description="New content")
    summary: str = Field("", description="Change summary")


class SourceResponse(BaseModel):
    source_id: str
    name: str
    source_type: str
    content: Any
    tags: list[str]
    metadata: dict[str, Any]
    version: int
    created_at: str
    updated_at: str


class VersionResponse(BaseModel):
    source_id: str
    version: int
    content: Any
    timestamp: str
    change_summary: str


# ─── Permissions ───

class AccessRuleSchema(BaseModel):
    allowed_tags: list[str] = Field(default_factory=list)
    permissions: list[str] = Field(default_factory=lambda: ["read"])
    denied_tags: list[str] = Field(default_factory=list)


class PolicySchema(BaseModel):
    roles: dict[str, AccessRuleSchema] = Field(default_factory=dict)
    default_deny: bool = True


class PermissionCheckRequest(BaseModel):
    role: str
    source_tags: list[str]
    permission: str = "read"


class PermissionCheckResponse(BaseModel):
    allowed: bool
    role: str
    source_tags: list[str]
    permission: str


# ─── Agent ───

class AgentCreate(BaseModel):
    name: str
    role: str


class AgentResponse(BaseModel):
    agent_id: str
    name: str
    role: str


class AgentQueryRequest(BaseModel):
    tags: list[str] | None = None
    source_id: str | None = None


class TraceStepResponse(BaseModel):
    step_type: str
    description: str
    source_ids: list[str]
    timestamp: str


class TraceResponse(BaseModel):
    trace_id: str
    agent_id: str
    agent_role: str
    action: str
    success: bool | None
    started_at: str
    completed_at: str | None
    steps: list[TraceStepResponse]


# ─── Approval ───

class ApprovalCreateRequest(BaseModel):
    agent_id: str
    action_description: str
    context: dict[str, Any] = Field(default_factory=dict)
    approvers: list[str] = Field(default_factory=list, description="Required approver IDs")
    auto_approve_condition: str | None = Field(None, description="Python expression for auto-approve (e.g. 'amount < 1000')")


class ApprovalDecisionRequest(BaseModel):
    approved: bool
    approver: str
    reason: str = ""


class ApprovalResponse(BaseModel):
    request_id: str
    agent_id: str
    action_description: str
    context: dict[str, Any]
    status: str
    approver: str
    decision_reason: str
    created_at: str
    decided_at: str | None


# ─── Audit ───

class AuditEventResponse(BaseModel):
    event_type: str
    actor: str
    action: str
    target: str
    details: dict[str, Any]
    result: str
    timestamp: str


class AuditQueryParams(BaseModel):
    event_type: str | None = None
    actor: str | None = None
    target: str | None = None
    limit: int = 100


# ─── Stats ───

class StatsResponse(BaseModel):
    registry: dict[str, Any]
    agents_count: int
    audit_counts: dict[str, int]
    pending_approvals: int

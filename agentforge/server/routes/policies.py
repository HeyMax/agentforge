"""Permission policy routes."""

from __future__ import annotations

from fastapi import APIRouter, Request

from agentforge.permissions.policy import AccessPolicy, AccessRule, Permission
from agentforge.permissions.enforcer import PermissionEnforcer
from agentforge.server.app import get_state
from agentforge.server.schemas import (
    PolicySchema, AccessRuleSchema, PermissionCheckRequest, PermissionCheckResponse,
)

router = APIRouter(tags=["Permissions"])


@router.get("/policies", response_model=PolicySchema)
def get_policies(request: Request):
    """Get current access policies."""
    state = get_state(request)
    roles = {}
    for role_name in state.policy.list_roles():
        rule = state.policy.get_rule(role_name)
        if rule:
            roles[role_name] = AccessRuleSchema(
                allowed_tags=rule.allowed_tags,
                permissions=[p.value for p in rule.permissions],
                denied_tags=rule.denied_tags,
            )
    return PolicySchema(roles=roles, default_deny=state.policy.default_deny)


@router.put("/policies", response_model=PolicySchema)
def update_policies(request: Request, body: PolicySchema):
    """Replace all access policies."""
    state = get_state(request)
    new_policy = AccessPolicy(default_deny=body.default_deny)
    for role_name, rule_schema in body.roles.items():
        perms = []
        for p in rule_schema.permissions:
            try:
                perms.append(Permission(p))
            except ValueError:
                perms.append(Permission.READ)
        new_policy.add_role(role_name, AccessRule(
            allowed_tags=rule_schema.allowed_tags,
            permissions=perms,
            denied_tags=rule_schema.denied_tags,
        ))
    state.policy = new_policy
    state.enforcer = PermissionEnforcer(new_policy)

    # Return the updated policy
    return body


@router.post("/policies/check", response_model=PermissionCheckResponse)
def check_permission(request: Request, body: PermissionCheckRequest):
    """Check if a role has access to sources with given tags."""
    state = get_state(request)
    try:
        perm = Permission(body.permission)
    except ValueError:
        perm = Permission.READ

    allowed = state.policy.check_access(body.role, body.source_tags, perm)
    return PermissionCheckResponse(
        allowed=allowed,
        role=body.role,
        source_tags=body.source_tags,
        permission=body.permission,
    )

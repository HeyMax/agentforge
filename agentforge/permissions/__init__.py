"""Permission management - RBAC-based knowledge access control."""

from agentforge.permissions.policy import AccessPolicy
from agentforge.permissions.enforcer import PermissionEnforcer

__all__ = ["AccessPolicy", "PermissionEnforcer"]

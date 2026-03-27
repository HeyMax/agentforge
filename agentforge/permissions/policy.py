"""Access policy definitions for RBAC-based knowledge access control."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Permission(str, Enum):
    """Permission levels for knowledge access."""

    READ = "read"
    WRITE = "write"
    ADMIN = "admin"


@dataclass
class AccessRule:
    """A single access rule mapping tags to permissions.

    Attributes:
        allowed_tags: Source tags this rule grants access to. Use ["*"] for all.
        permissions: What actions are allowed.
        denied_tags: Explicitly denied tags (takes precedence over allowed).
    """

    allowed_tags: list[str] = field(default_factory=list)
    permissions: list[Permission] = field(
        default_factory=lambda: [Permission.READ]
    )
    denied_tags: list[str] = field(default_factory=list)


@dataclass
class AccessPolicy:
    """RBAC policy: maps agent roles to access rules.

    Example:
        >>> policy = AccessPolicy()
        >>> policy.add_role("sales", AccessRule(
        ...     allowed_tags=["product", "pricing"],
        ...     permissions=[Permission.READ],
        ... ))
        >>> policy.add_role("finance", AccessRule(
        ...     allowed_tags=["financial", "pricing"],
        ...     permissions=[Permission.READ, Permission.WRITE],
        ...     denied_tags=["hr_confidential"],
        ... ))
    """

    rules: dict[str, AccessRule] = field(default_factory=dict)
    default_deny: bool = True  # Deny access if no rule matches

    def add_role(self, role: str, rule: AccessRule) -> None:
        """Add or update an access rule for a role."""
        self.rules[role] = rule

    def remove_role(self, role: str) -> bool:
        """Remove a role's access rule."""
        return self.rules.pop(role, None) is not None

    def get_rule(self, role: str) -> AccessRule | None:
        """Get the access rule for a role."""
        return self.rules.get(role)

    def check_access(
        self, role: str, source_tags: list[str], permission: Permission = Permission.READ
    ) -> bool:
        """Check if a role has the given permission for sources with these tags.

        Args:
            role: The agent's role.
            source_tags: Tags of the knowledge source being accessed.
            permission: The permission level required.

        Returns:
            True if access is allowed, False otherwise.
        """
        rule = self.rules.get(role)
        if rule is None:
            return not self.default_deny

        # Check permission level
        if permission not in rule.permissions:
            return False

        # Check denied tags first (deny takes precedence)
        for tag in source_tags:
            if tag in rule.denied_tags:
                return False

        # Check allowed tags
        if "*" in rule.allowed_tags:
            return True

        # At least one source tag must be in allowed tags
        return any(tag in rule.allowed_tags for tag in source_tags)

    def list_roles(self) -> list[str]:
        """List all defined roles."""
        return list(self.rules.keys())

    def to_dict(self) -> dict[str, Any]:
        """Serialize policy to dict."""
        return {
            role: {
                "allowed_tags": rule.allowed_tags,
                "permissions": [p.value for p in rule.permissions],
                "denied_tags": rule.denied_tags,
            }
            for role, rule in self.rules.items()
        }

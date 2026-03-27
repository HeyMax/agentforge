"""Permission enforcer - intercepts and validates knowledge access requests."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from agentforge.permissions.policy import AccessPolicy, Permission
from agentforge.registry.source import KnowledgeSource

logger = logging.getLogger(__name__)


@dataclass
class AccessAttempt:
    """Record of an access attempt."""

    agent_id: str
    agent_role: str
    source_id: str
    source_name: str
    permission: Permission
    allowed: bool
    reason: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class PermissionEnforcer:
    """Enforces access policies on knowledge queries.

    Acts as a gatekeeper between agents and the knowledge registry.
    All access attempts are logged for audit purposes.

    Example:
        >>> enforcer = PermissionEnforcer(policy)
        >>> allowed, reason = enforcer.check(agent_id="agent-1", role="sales", source=source)
    """

    def __init__(self, policy: AccessPolicy) -> None:
        self._policy = policy
        self._access_log: list[AccessAttempt] = []

    @property
    def policy(self) -> AccessPolicy:
        return self._policy

    @policy.setter
    def policy(self, new_policy: AccessPolicy) -> None:
        self._policy = new_policy

    def check(
        self,
        agent_id: str,
        role: str,
        source: KnowledgeSource,
        permission: Permission = Permission.READ,
    ) -> tuple[bool, str]:
        """Check if an agent is allowed to access a knowledge source.

        Args:
            agent_id: The requesting agent's ID.
            role: The agent's role.
            source: The knowledge source being accessed.
            permission: The permission level required.

        Returns:
            Tuple of (allowed: bool, reason: str).
        """
        allowed = self._policy.check_access(role, source.tags, permission)

        if allowed:
            reason = f"Access granted: role '{role}' has {permission.value} access to tags {source.tags}"
        else:
            reason = f"Access denied: role '{role}' lacks {permission.value} permission for tags {source.tags}"

        attempt = AccessAttempt(
            agent_id=agent_id,
            agent_role=role,
            source_id=source.source_id,
            source_name=source.name,
            permission=permission,
            allowed=allowed,
            reason=reason,
        )
        self._access_log.append(attempt)

        if not allowed:
            logger.warning(
                "Access denied: agent=%s role=%s source=%s permission=%s",
                agent_id, role, source.name, permission.value,
            )

        return allowed, reason

    def get_access_log(
        self, agent_id: str | None = None, allowed: bool | None = None
    ) -> list[AccessAttempt]:
        """Get access attempt records, optionally filtered."""
        log = self._access_log
        if agent_id is not None:
            log = [a for a in log if a.agent_id == agent_id]
        if allowed is not None:
            log = [a for a in log if a.allowed == allowed]
        return log

    def get_denied_attempts(self) -> list[AccessAttempt]:
        """Get all denied access attempts."""
        return self.get_access_log(allowed=False)

    def clear_log(self) -> None:
        """Clear the access log."""
        self._access_log.clear()

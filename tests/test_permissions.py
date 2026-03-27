"""Tests for the permissions module."""

from agentforge.permissions.policy import AccessPolicy, AccessRule, Permission
from agentforge.permissions.enforcer import PermissionEnforcer
from agentforge.registry.source import KnowledgeSource, SourceType


def _make_source(tags: list[str]) -> KnowledgeSource:
    return KnowledgeSource(name="Test", source_type=SourceType.DOCUMENT, content="x", tags=tags)


def test_policy_basic_allow():
    policy = AccessPolicy()
    policy.add_role("sales", AccessRule(allowed_tags=["product"], permissions=[Permission.READ]))
    assert policy.check_access("sales", ["product"], Permission.READ) is True


def test_policy_deny_wrong_tag():
    policy = AccessPolicy()
    policy.add_role("sales", AccessRule(allowed_tags=["product"], permissions=[Permission.READ]))
    assert policy.check_access("sales", ["financial"], Permission.READ) is False


def test_policy_deny_wrong_permission():
    policy = AccessPolicy()
    policy.add_role("sales", AccessRule(allowed_tags=["product"], permissions=[Permission.READ]))
    assert policy.check_access("sales", ["product"], Permission.WRITE) is False


def test_policy_denied_tags_override():
    policy = AccessPolicy()
    policy.add_role("finance", AccessRule(
        allowed_tags=["*"],
        permissions=[Permission.READ],
        denied_tags=["hr_secret"],
    ))
    assert policy.check_access("finance", ["product"], Permission.READ) is True
    assert policy.check_access("finance", ["hr_secret"], Permission.READ) is False


def test_policy_wildcard():
    policy = AccessPolicy()
    policy.add_role("admin", AccessRule(
        allowed_tags=["*"],
        permissions=[Permission.READ, Permission.WRITE, Permission.ADMIN],
    ))
    assert policy.check_access("admin", ["anything"], Permission.ADMIN) is True


def test_policy_unknown_role_default_deny():
    policy = AccessPolicy(default_deny=True)
    assert policy.check_access("unknown", ["product"], Permission.READ) is False


def test_policy_unknown_role_default_allow():
    policy = AccessPolicy(default_deny=False)
    assert policy.check_access("unknown", ["product"], Permission.READ) is True


def test_enforcer_logs_attempts():
    policy = AccessPolicy()
    policy.add_role("sales", AccessRule(allowed_tags=["product"], permissions=[Permission.READ]))
    enforcer = PermissionEnforcer(policy)
    source = _make_source(["product"])

    allowed, _ = enforcer.check("agent-1", "sales", source)
    assert allowed is True

    denied_source = _make_source(["financial"])
    allowed, _ = enforcer.check("agent-1", "sales", denied_source)
    assert allowed is False

    log = enforcer.get_access_log()
    assert len(log) == 2
    assert log[0].allowed is True
    assert log[1].allowed is False


def test_enforcer_denied_attempts():
    policy = AccessPolicy()
    policy.add_role("sales", AccessRule(allowed_tags=["product"], permissions=[Permission.READ]))
    enforcer = PermissionEnforcer(policy)

    enforcer.check("a1", "sales", _make_source(["product"]))
    enforcer.check("a1", "sales", _make_source(["secret"]))
    enforcer.check("a2", "sales", _make_source(["secret"]))

    denied = enforcer.get_denied_attempts()
    assert len(denied) == 2


def test_remove_role():
    policy = AccessPolicy()
    policy.add_role("temp", AccessRule(allowed_tags=["x"]))
    assert policy.remove_role("temp") is True
    assert policy.remove_role("temp") is False

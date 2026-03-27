#!/usr/bin/env python3
"""AgentForge Enterprise Demo - Multi-agent collaboration scenario.

Simulates a realistic enterprise setup where:
- Sales, Customer Service, and Finance agents share a unified knowledge base
- Each agent has different access permissions
- Customer service needs human approval for refunds
- All decisions are fully traceable
- Knowledge updates are broadcast to subscribed agents in real-time
"""

from agentforge import (
    KnowledgeRegistry,
    KnowledgeSource,
    SourceType,
    AccessPolicy,
    PermissionEnforcer,
    KnowledgeBroadcaster,
    ApprovalNode,
    ApprovalWorkflow,
    DecisionTrace,
    AuditLogger,
    ForgeAgent,
)
from agentforge.permissions.policy import AccessRule, Permission
from agentforge.sync.broadcaster import ChangeEvent, ChangeType
from agentforge.approval.node import ApprovalStatus


def main():
    print("=" * 70)
    print("  AgentForge Enterprise Demo")
    print("  Multi-Agent Collaboration with Unified Knowledge")
    print("=" * 70)

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Infrastructure Setup
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    registry = KnowledgeRegistry()
    broadcaster = KnowledgeBroadcaster()
    tracer = DecisionTrace()
    audit = AuditLogger(enable_python_logging=False)

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Step 1: Register Enterprise Knowledge
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    print("\n[Step 1] Registering enterprise knowledge sources...\n")

    sources = {
        "products": KnowledgeSource(
            name="Product Catalog 2024",
            source_type=SourceType.DOCUMENT,
            content={
                "AgentForge Enterprise": {"price": 99999, "features": ["SSO", "audit", "SLA"]},
                "AgentForge Starter": {"price": 9999, "features": ["basic agents", "5 sources"]},
                "AgentForge Cloud": {"price": 29999, "features": ["managed infra", "auto-scale"]},
            },
            tags=["product", "sales", "customer_service"],
        ),
        "refund_policy": KnowledgeSource(
            name="Refund & Return Policy",
            source_type=SourceType.DOCUMENT,
            content={
                "policy": "Full refund within 30 days, 50% refund within 60 days.",
                "auto_approve_threshold": 1000,
                "manager_approval_threshold": 10000,
            },
            tags=["policy", "customer_service", "finance"],
        ),
        "customer_data": KnowledgeSource(
            name="Customer Database",
            source_type=SourceType.DATABASE,
            content={
                "customer_001": {"name": "Acme Corp", "plan": "Enterprise", "spent": 250000},
                "customer_002": {"name": "StartupXYZ", "plan": "Starter", "spent": 9999},
            },
            tags=["customer", "sales", "customer_service"],
        ),
        "financials": KnowledgeSource(
            name="Q4 Financial Summary",
            source_type=SourceType.DOCUMENT,
            content={"revenue": 5000000, "arr": 12000000, "burn_rate": 800000},
            tags=["financial", "confidential"],
        ),
    }

    for key, source in sources.items():
        sid = registry.register(source)
        print(f"  + {source.name:30s}  tags={source.tags}")

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Step 2: Define Access Policies
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    print("\n[Step 2] Configuring RBAC policies...\n")

    policy = AccessPolicy()

    policy.add_role("sales", AccessRule(
        allowed_tags=["product", "sales", "customer"],
        permissions=[Permission.READ],
        denied_tags=["financial", "confidential"],
    ))

    policy.add_role("customer_service", AccessRule(
        allowed_tags=["product", "customer_service", "customer", "policy"],
        permissions=[Permission.READ],
        denied_tags=["financial", "confidential"],
    ))

    policy.add_role("finance", AccessRule(
        allowed_tags=["financial", "policy", "product"],
        permissions=[Permission.READ, Permission.WRITE],
        denied_tags=["customer"],  # Finance doesn't see raw customer data
    ))

    enforcer = PermissionEnforcer(policy)

    for role in policy.list_roles():
        rule = policy.get_rule(role)
        print(f"  {role:20s}  read={rule.allowed_tags}  deny={rule.denied_tags}")

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Step 3: Create Agents
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    print("\n[Step 3] Initializing agents...\n")

    sales = ForgeAgent(
        name="Sales Bot", role="sales",
        registry=registry, enforcer=enforcer,
        broadcaster=broadcaster, tracer=tracer, audit=audit,
    )
    cs = ForgeAgent(
        name="CS Bot", role="customer_service",
        registry=registry, enforcer=enforcer,
        broadcaster=broadcaster, tracer=tracer, audit=audit,
    )
    finance = ForgeAgent(
        name="Finance Bot", role="finance",
        registry=registry, enforcer=enforcer,
        broadcaster=broadcaster, tracer=tracer, audit=audit,
    )

    print(f"  {sales}")
    print(f"  {cs}")
    print(f"  {finance}")

    # Subscribe agents to relevant knowledge
    sales.subscribe_to(sources["products"].source_id, "Product Catalog")
    cs.subscribe_to(sources["refund_policy"].source_id, "Refund Policy")
    cs.subscribe_to(sources["products"].source_id, "Product Catalog")

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Step 4: Simulate Business Scenario
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    print("\n" + "─" * 70)
    print("  Scenario: Customer requests a $5,000 refund")
    print("─" * 70)

    # CS Agent looks up customer and refund policy
    print("\n  [CS Bot] Looking up customer info and refund policy...")
    cs_knowledge = cs.query_knowledge(tags=["customer", "policy"])
    for k in cs_knowledge:
        print(f"    Found: {k.name}")

    # CS Agent also tries to access financials (should be denied)
    print("\n  [CS Bot] Attempting to access financial data...")
    finance_knowledge = cs.query_knowledge(tags=["financial"])
    if not finance_knowledge:
        print("    DENIED - CS Bot cannot access financial data (as expected)")

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Step 5: Approval Workflow
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    print("\n" + "─" * 70)
    print("  Approval Workflow: Refund requires manager sign-off")
    print("─" * 70)

    # Define approval workflow
    refund_workflow = ApprovalWorkflow("refund-approval")

    # Auto-approve small refunds
    refund_workflow.add_node(ApprovalNode(
        name="auto-check",
        auto_approve_condition=lambda req: req.context.get("amount", 0) < 1000,
    ))

    # Manager approval for larger amounts
    refund_workflow.add_node(ApprovalNode(
        name="manager-review",
        required_approvers=["manager-zhang", "manager-li"],
    ))

    # Start workflow for $5,000 refund
    print("\n  [CS Bot] Initiating refund approval for $5,000...")
    instance = refund_workflow.start(
        agent_id=cs.agent_id,
        action_description="Refund $5,000 to Acme Corp (Order #12345)",
        context={"amount": 5000, "customer": "Acme Corp", "reason": "Service issue"},
    )

    # Walk through each pending step
    while not instance.completed:
        current = instance.current_node
        if current is None:
            break
        node, request = current
        print(f"    Step: {node.name} | Status: {request.status.value}")

        if request.status == ApprovalStatus.PENDING:
            if node.name == "auto-check":
                # Amount >= threshold, needs manual pass-through
                print(f"    -> $5,000 exceeds auto-approve threshold, escalating...")
                refund_workflow.decide(instance, approved=True, approver="system", reason="Escalated to manager")
            elif node.name == "manager-review":
                print(f"    -> Waiting for: {node.required_approvers}")
                print("\n  [Manager Zhang] Reviewing and approving...")
                refund_workflow.decide(instance, approved=True, approver="manager-zhang", reason="Valid complaint, approved per policy")

    print(f"    Final status: {instance.final_status.value}")
    print(f"    Workflow completed: {instance.completed}")

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Step 6: Knowledge Update & Sync
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    print("\n" + "─" * 70)
    print("  Knowledge Sync: Product price update broadcast")
    print("─" * 70)

    print("\n  [Admin] Updating product prices...")
    registry.update_source(
        sources["products"].source_id,
        {
            "AgentForge Enterprise": {"price": 89999, "features": ["SSO", "audit", "SLA"]},
            "AgentForge Starter": {"price": 7999, "features": ["basic agents", "5 sources"]},
            "AgentForge Cloud": {"price": 24999, "features": ["managed infra", "auto-scale"]},
        },
        summary="Q1 price reduction campaign",
    )

    # Broadcast the change
    event = ChangeEvent(
        source_id=sources["products"].source_id,
        source_name="Product Catalog 2024",
        change_type=ChangeType.UPDATED,
        new_version=2,
    )
    notified = broadcaster.publish(event)
    print(f"  Notified {notified} agents of price update")

    # Check what agents received
    print(f"\n  [Sales Bot] Received updates: {len(sales.get_updates())}")
    print(f"  [CS Bot] Received updates: {len(cs.get_updates())}")

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Step 7: Observability Report
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    print("\n" + "─" * 70)
    print("  Observability: Full system report")
    print("─" * 70)

    # Version history
    print("\n  Knowledge Version History:")
    history = registry.version_manager.get_history(sources["products"].source_id)
    for record in history:
        print(f"    v{record.version}: {record.change_summary} ({record.timestamp.strftime('%H:%M:%S')})")

    # Audit summary
    print("\n  Audit Event Summary:")
    counts = audit.count_by_type()
    for event_type, count in counts.items():
        print(f"    {event_type}: {count}")

    # Permission denials
    print("\n  Permission Denials:")
    for attempt in enforcer.get_denied_attempts():
        print(f"    {attempt.agent_role:20s} -> {attempt.source_name}")

    # Decision traces
    print("\n  Decision Traces:")
    for trace in tracer.get_traces(limit=5):
        steps_summary = ", ".join(s.step_type for s in trace.steps)
        print(f"    [{trace.agent_role}] {trace.action}: {len(trace.steps)} steps ({steps_summary})")

    # Registry stats
    print("\n  Registry Stats:")
    stats = registry.stats()
    print(f"    Total sources: {stats['total_sources']}")
    print(f"    Total tags: {stats['total_tags']}")

    print("\n" + "=" * 70)
    print("  Enterprise demo complete!")
    print("  All agent actions are permission-controlled, audited, and traceable.")
    print("=" * 70)


if __name__ == "__main__":
    main()

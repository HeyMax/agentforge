#!/usr/bin/env python3
"""AgentForge Quickstart - 5 minutes to get started.

This example demonstrates:
1. Register knowledge sources
2. Set up permissions (RBAC)
3. Create agents with different roles
4. Query knowledge (with automatic permission enforcement)
5. See permission denials in action
"""

from agentforge import (
    KnowledgeRegistry,
    KnowledgeSource,
    SourceType,
    AccessPolicy,
    PermissionEnforcer,
    ForgeAgent,
)
from agentforge.permissions.policy import AccessRule, Permission


def main():
    print("=" * 60)
    print("  AgentForge Quickstart Demo")
    print("=" * 60)

    # ─── Step 1: Create Knowledge Registry ───
    print("\n[1] Creating Knowledge Registry...")
    registry = KnowledgeRegistry()

    # Register knowledge sources
    product_kb = KnowledgeSource(
        name="Product Catalog",
        source_type=SourceType.DOCUMENT,
        content={
            "products": [
                {"name": "AgentForge Enterprise", "price": 99999, "category": "platform"},
                {"name": "AgentForge Starter", "price": 9999, "category": "platform"},
            ]
        },
        tags=["product", "sales"],
    )

    finance_kb = KnowledgeSource(
        name="Financial Reports Q4",
        source_type=SourceType.DOCUMENT,
        content={
            "revenue": 5000000,
            "expenses": 3200000,
            "profit_margin": "36%",
        },
        tags=["financial", "confidential"],
    )

    hr_kb = KnowledgeSource(
        name="Employee Salary Data",
        source_type=SourceType.DATABASE,
        content={"avg_salary": 150000, "headcount": 42},
        tags=["hr", "confidential", "salary"],
    )

    for source in [product_kb, finance_kb, hr_kb]:
        registry.register(source)
        print(f"  Registered: {source.name} (tags: {source.tags})")

    # ─── Step 2: Set Up Permissions ───
    print("\n[2] Setting up access policies...")
    policy = AccessPolicy()

    policy.add_role("sales", AccessRule(
        allowed_tags=["product", "sales", "pricing"],
        permissions=[Permission.READ],
    ))

    policy.add_role("finance", AccessRule(
        allowed_tags=["financial", "product"],
        permissions=[Permission.READ, Permission.WRITE],
        denied_tags=["hr", "salary"],
    ))

    policy.add_role("hr", AccessRule(
        allowed_tags=["hr", "salary"],
        permissions=[Permission.READ, Permission.WRITE],
    ))

    enforcer = PermissionEnforcer(policy)
    print(f"  Roles defined: {policy.list_roles()}")

    # ─── Step 3: Create Agents ───
    print("\n[3] Creating agents...")
    sales_agent = ForgeAgent(
        name="Sales Assistant",
        role="sales",
        registry=registry,
        enforcer=enforcer,
    )

    finance_agent = ForgeAgent(
        name="Finance Analyst",
        role="finance",
        registry=registry,
        enforcer=enforcer,
    )

    print(f"  Created: {sales_agent}")
    print(f"  Created: {finance_agent}")

    # ─── Step 4: Query Knowledge ───
    print("\n[4] Sales Agent queries all knowledge...")
    sales_results = sales_agent.query_knowledge()
    print(f"  Accessible sources ({len(sales_results)}):")
    for source in sales_results:
        print(f"    - {source.name}")

    print("\n[5] Finance Agent queries all knowledge...")
    finance_results = finance_agent.query_knowledge()
    print(f"  Accessible sources ({len(finance_results)}):")
    for source in finance_results:
        print(f"    - {source.name}")

    # ─── Step 5: Check Permission Denials ───
    print("\n[6] Permission denials:")
    denied = enforcer.get_denied_attempts()
    for attempt in denied:
        print(f"  DENIED: agent={attempt.agent_role}, source={attempt.source_name}")
        print(f"          reason: {attempt.reason}")

    # ─── Step 6: Decision Traces ───
    print("\n[7] Decision traces for Sales Agent:")
    for trace in sales_agent.get_traces():
        print(f"  Trace: {trace.action}")
        for step in trace.steps:
            status = "OK" if "Accessed" in step.description else "DENIED"
            print(f"    [{status}] {step.description}")

    print("\n" + "=" * 60)
    print("  Demo complete! All knowledge access is tracked and audited.")
    print("=" * 60)


if __name__ == "__main__":
    main()

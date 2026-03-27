"""Run the AgentForge server: python -m agentforge.server"""

import argparse


def main():
    parser = argparse.ArgumentParser(description="AgentForge API Server")
    parser.add_argument("--host", default="0.0.0.0", help="Bind host (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000)")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload for development")
    parser.add_argument("--demo", action="store_true", help="Load demo data on startup")
    args = parser.parse_args()

    try:
        import uvicorn
    except ImportError:
        print("Error: uvicorn is required. Install with: pip install agentforge[server]")
        return

    from agentforge.server.app import create_app, AppState

    state = AppState()

    if args.demo:
        _load_demo_data(state)
        print("Demo data loaded!")

    app = create_app(state)

    print(f"\n  AgentForge API Server v0.2.0")
    print(f"  Dashboard: http://{args.host}:{args.port}/")
    print(f"  API Docs:  http://{args.host}:{args.port}/docs")
    print()

    uvicorn.run(app, host=args.host, port=args.port, reload=args.reload)


def _load_demo_data(state):
    """Load sample data for demonstration."""
    from agentforge.registry.source import KnowledgeSource, SourceType
    from agentforge.permissions.policy import AccessRule, Permission
    from agentforge.agent.base import ForgeAgent

    # Knowledge sources
    sources = [
        KnowledgeSource(
            name="Product Catalog",
            source_type=SourceType.DOCUMENT,
            content={"AgentForge Enterprise": {"price": 99999}, "AgentForge Starter": {"price": 9999}},
            tags=["product", "sales"],
        ),
        KnowledgeSource(
            name="Refund Policy",
            source_type=SourceType.DOCUMENT,
            content={"policy": "Full refund within 30 days", "max_auto_approve": 1000},
            tags=["policy", "customer_service"],
        ),
        KnowledgeSource(
            name="Q4 Financials",
            source_type=SourceType.DOCUMENT,
            content={"revenue": 5000000, "profit_margin": "36%"},
            tags=["financial", "confidential"],
        ),
        KnowledgeSource(
            name="Employee Directory",
            source_type=SourceType.DATABASE,
            content={"headcount": 42, "departments": ["Engineering", "Sales", "Finance"]},
            tags=["hr", "internal"],
        ),
    ]
    for s in sources:
        state.registry.register(s)

    # Policies
    state.policy.add_role("sales", AccessRule(
        allowed_tags=["product", "sales"],
        permissions=[Permission.READ],
        denied_tags=["financial", "hr"],
    ))
    state.policy.add_role("customer_service", AccessRule(
        allowed_tags=["product", "customer_service", "policy"],
        permissions=[Permission.READ],
        denied_tags=["financial", "hr"],
    ))
    state.policy.add_role("finance", AccessRule(
        allowed_tags=["financial", "product", "policy"],
        permissions=[Permission.READ, Permission.WRITE],
        denied_tags=["hr"],
    ))
    state.enforcer.policy = state.policy

    # Agents
    for name, role in [("Sales Bot", "sales"), ("CS Bot", "customer_service"), ("Finance Bot", "finance")]:
        agent = ForgeAgent(
            name=name, role=role,
            registry=state.registry, enforcer=state.enforcer,
            tracer=state.tracer, audit=state.audit,
        )
        state.agents[agent.agent_id] = agent
        # Generate some audit events
        agent.query_knowledge()


if __name__ == "__main__":
    main()

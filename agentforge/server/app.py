"""FastAPI application factory and global state management."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from agentforge.registry.center import KnowledgeRegistry
from agentforge.permissions.policy import AccessPolicy
from agentforge.permissions.enforcer import PermissionEnforcer
from agentforge.sync.broadcaster import KnowledgeBroadcaster
from agentforge.observability.trace import DecisionTrace
from agentforge.observability.audit import AuditLogger
from agentforge.agent.base import ForgeAgent
from agentforge.approval.workflow import ApprovalWorkflow
from agentforge.approval.node import ApprovalNode, ApprovalRequest


@dataclass
class AppState:
    """Global application state shared across all routes."""

    registry: KnowledgeRegistry = field(default_factory=KnowledgeRegistry)
    policy: AccessPolicy = field(default_factory=AccessPolicy)
    enforcer: PermissionEnforcer | None = None
    broadcaster: KnowledgeBroadcaster = field(default_factory=KnowledgeBroadcaster)
    tracer: DecisionTrace = field(default_factory=DecisionTrace)
    audit: AuditLogger = field(default_factory=lambda: AuditLogger(enable_python_logging=False))
    agents: dict[str, ForgeAgent] = field(default_factory=dict)
    approval_nodes: dict[str, ApprovalNode] = field(default_factory=dict)
    approval_requests: dict[str, ApprovalRequest] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.enforcer is None:
            self.enforcer = PermissionEnforcer(self.policy)


def create_app(state: AppState | None = None) -> FastAPI:
    """Create and configure the FastAPI application.

    Args:
        state: Optional pre-configured application state.
               If None, creates fresh state with defaults.

    Returns:
        Configured FastAPI application.
    """
    app = FastAPI(
        title="AgentForge API",
        description="Enterprise-grade multi-agent knowledge synchronization framework",
        version="0.2.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.state.forge = state or AppState()

    # Import and include routers
    from agentforge.server.routes.sources import router as sources_router
    from agentforge.server.routes.policies import router as policies_router
    from agentforge.server.routes.agents import router as agents_router
    from agentforge.server.routes.approvals import router as approvals_router
    from agentforge.server.routes.audit import router as audit_router

    app.include_router(sources_router, prefix="/api/v1")
    app.include_router(policies_router, prefix="/api/v1")
    app.include_router(agents_router, prefix="/api/v1")
    app.include_router(approvals_router, prefix="/api/v1")
    app.include_router(audit_router, prefix="/api/v1")

    @app.get("/health")
    def health_check():
        return {"status": "ok", "version": "0.2.0"}

    # Serve Web Dashboard
    static_dir = Path(__file__).parent / "static"
    if static_dir.exists():
        @app.get("/")
        def dashboard():
            return FileResponse(static_dir / "index.html")

        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    return app


def get_state(request) -> AppState:
    """Extract AppState from a request (used in route dependencies)."""
    return request.app.state.forge

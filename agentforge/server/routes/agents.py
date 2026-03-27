"""Agent management and query routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from agentforge.agent.base import ForgeAgent
from agentforge.server.app import get_state
from agentforge.server.schemas import (
    AgentCreate, AgentResponse, AgentQueryRequest, SourceResponse, TraceResponse, TraceStepResponse,
)

router = APIRouter(tags=["Agents"])


@router.get("/agents", response_model=list[AgentResponse])
def list_agents(request: Request):
    """List all registered agents."""
    state = get_state(request)
    return [
        AgentResponse(agent_id=a.agent_id, name=a.name, role=a.role)
        for a in state.agents.values()
    ]


@router.post("/agents", response_model=AgentResponse, status_code=201)
def create_agent(request: Request, body: AgentCreate):
    """Register a new agent."""
    state = get_state(request)
    agent = ForgeAgent(
        name=body.name,
        role=body.role,
        registry=state.registry,
        enforcer=state.enforcer,
        broadcaster=state.broadcaster,
        tracer=state.tracer,
        audit=state.audit,
    )
    state.agents[agent.agent_id] = agent
    return AgentResponse(agent_id=agent.agent_id, name=agent.name, role=agent.role)


@router.post("/agents/{agent_id}/query", response_model=list[SourceResponse])
def query_knowledge(request: Request, agent_id: str, body: AgentQueryRequest):
    """Query knowledge through an agent (with permission enforcement)."""
    state = get_state(request)
    agent = state.agents.get(agent_id)
    if agent is None:
        raise HTTPException(404, "Agent not found")

    results = agent.query_knowledge(
        tags=body.tags,
        source_id=body.source_id,
    )

    return [
        {
            "source_id": s.source_id,
            "name": s.name,
            "source_type": s.source_type.value,
            "content": s.content,
            "tags": s.tags,
            "metadata": s.metadata,
            "version": s.version,
            "created_at": s.created_at.isoformat(),
            "updated_at": s.updated_at.isoformat(),
        }
        for s in results
    ]


@router.get("/agents/{agent_id}/traces", response_model=list[TraceResponse])
def get_agent_traces(request: Request, agent_id: str):
    """Get decision traces for an agent."""
    state = get_state(request)
    agent = state.agents.get(agent_id)
    if agent is None:
        raise HTTPException(404, "Agent not found")

    traces = agent.get_traces()
    return [
        TraceResponse(
            trace_id=t.trace_id,
            agent_id=t.agent_id,
            agent_role=t.agent_role,
            action=t.action,
            success=t.success,
            started_at=t.started_at.isoformat(),
            completed_at=t.completed_at.isoformat() if t.completed_at else None,
            steps=[
                TraceStepResponse(
                    step_type=s.step_type,
                    description=s.description,
                    source_ids=s.source_ids,
                    timestamp=s.timestamp.isoformat(),
                )
                for s in t.steps
            ],
        )
        for t in traces
    ]

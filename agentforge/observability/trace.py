"""Decision tracing - records the full chain of knowledge queries and decisions."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class TraceStep:
    """A single step in a decision trace."""

    step_type: str  # "knowledge_query", "reasoning", "action", "approval"
    description: str
    input_data: dict[str, Any] = field(default_factory=dict)
    output_data: dict[str, Any] = field(default_factory=dict)
    source_ids: list[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    duration_ms: float = 0


@dataclass
class TraceRecord:
    """A complete decision trace for one agent action.

    Captures the full chain: what knowledge was queried, what reasoning
    was applied, what action was taken, and whether approval was needed.
    """

    trace_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    agent_id: str = ""
    agent_role: str = ""
    action: str = ""
    steps: list[TraceStep] = field(default_factory=list)
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime | None = None
    success: bool | None = None

    def add_step(self, step: TraceStep) -> None:
        """Add a step to this trace."""
        self.steps.append(step)

    def add_knowledge_query(
        self, description: str, source_ids: list[str], result: Any = None
    ) -> TraceStep:
        """Convenience: add a knowledge query step."""
        step = TraceStep(
            step_type="knowledge_query",
            description=description,
            source_ids=source_ids,
            output_data={"result": str(result)[:500] if result else ""},
        )
        self.steps.append(step)
        return step

    def add_reasoning(self, description: str, input_data: dict | None = None, output_data: dict | None = None) -> TraceStep:
        """Convenience: add a reasoning step."""
        step = TraceStep(
            step_type="reasoning",
            description=description,
            input_data=input_data or {},
            output_data=output_data or {},
        )
        self.steps.append(step)
        return step

    def add_action(self, description: str, result: Any = None) -> TraceStep:
        """Convenience: add an action step."""
        step = TraceStep(
            step_type="action",
            description=description,
            output_data={"result": str(result)[:500] if result else ""},
        )
        self.steps.append(step)
        return step

    def complete(self, success: bool = True) -> None:
        """Mark this trace as completed."""
        self.completed_at = datetime.now(timezone.utc)
        self.success = success

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "agent_id": self.agent_id,
            "agent_role": self.agent_role,
            "action": self.action,
            "success": self.success,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "steps": [
                {
                    "step_type": s.step_type,
                    "description": s.description,
                    "source_ids": s.source_ids,
                    "timestamp": s.timestamp.isoformat(),
                }
                for s in self.steps
            ],
        }


class DecisionTrace:
    """Manages decision traces across all agents.

    Provides a centralized store for all traces, enabling full
    observability into agent decision-making.
    """

    def __init__(self) -> None:
        self._traces: list[TraceRecord] = []

    def start_trace(self, agent_id: str, agent_role: str, action: str) -> TraceRecord:
        """Start a new decision trace."""
        record = TraceRecord(agent_id=agent_id, agent_role=agent_role, action=action)
        self._traces.append(record)
        return record

    def get_traces(
        self,
        agent_id: str | None = None,
        success: bool | None = None,
        limit: int = 100,
    ) -> list[TraceRecord]:
        """Query traces with optional filters."""
        results = self._traces
        if agent_id is not None:
            results = [t for t in results if t.agent_id == agent_id]
        if success is not None:
            results = [t for t in results if t.success == success]
        return results[-limit:]

    def get_trace(self, trace_id: str) -> TraceRecord | None:
        """Get a specific trace by ID."""
        for trace in self._traces:
            if trace.trace_id == trace_id:
                return trace
        return None

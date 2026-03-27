"""Knowledge Source CRUD routes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from agentforge.registry.source import KnowledgeSource, SourceType
from agentforge.server.app import get_state
from agentforge.server.schemas import (
    SourceCreate, SourceUpdate, SourceResponse, VersionResponse,
)

router = APIRouter(tags=["Knowledge Sources"])


def _source_to_response(source: KnowledgeSource) -> dict:
    return {
        "source_id": source.source_id,
        "name": source.name,
        "source_type": source.source_type.value,
        "content": source.content,
        "tags": source.tags,
        "metadata": source.metadata,
        "version": source.version,
        "created_at": source.created_at.isoformat(),
        "updated_at": source.updated_at.isoformat(),
    }


@router.get("/sources", response_model=list[SourceResponse])
def list_sources(request: Request, tags: str | None = None):
    """List all knowledge sources, optionally filtered by tags."""
    state = get_state(request)
    if tags:
        tag_list = [t.strip() for t in tags.split(",")]
        sources = state.registry.query_by_tags(tag_list)
    else:
        sources = state.registry.list_all()
    return [_source_to_response(s) for s in sources]


@router.post("/sources", response_model=SourceResponse, status_code=201)
def create_source(request: Request, body: SourceCreate):
    """Register a new knowledge source."""
    state = get_state(request)
    try:
        source_type = SourceType(body.source_type)
    except ValueError:
        raise HTTPException(400, f"Invalid source_type: {body.source_type}")

    source = KnowledgeSource(
        name=body.name,
        source_type=source_type,
        content=body.content,
        tags=body.tags,
        metadata=body.metadata,
    )
    state.registry.register(source)
    return _source_to_response(source)


@router.get("/sources/{source_id}", response_model=SourceResponse)
def get_source(request: Request, source_id: str):
    """Get a knowledge source by ID."""
    state = get_state(request)
    source = state.registry.get(source_id)
    if source is None:
        raise HTTPException(404, "Source not found")
    return _source_to_response(source)


@router.put("/sources/{source_id}", response_model=SourceResponse)
def update_source(request: Request, source_id: str, body: SourceUpdate):
    """Update a knowledge source's content."""
    state = get_state(request)
    success = state.registry.update_source(source_id, body.content, body.summary)
    if not success:
        raise HTTPException(404, "Source not found")
    source = state.registry.get(source_id)
    return _source_to_response(source)


@router.delete("/sources/{source_id}")
def delete_source(request: Request, source_id: str):
    """Unregister a knowledge source."""
    state = get_state(request)
    success = state.registry.unregister(source_id)
    if not success:
        raise HTTPException(404, "Source not found")
    return {"deleted": True, "source_id": source_id}


@router.get("/sources/{source_id}/versions", response_model=list[VersionResponse])
def get_versions(request: Request, source_id: str):
    """Get version history for a knowledge source."""
    state = get_state(request)
    source = state.registry.get(source_id)
    if source is None:
        raise HTTPException(404, "Source not found")
    history = state.registry.version_manager.get_history(source_id)
    return [
        {
            "source_id": r.source_id,
            "version": r.version,
            "content": r.content,
            "timestamp": r.timestamp.isoformat(),
            "change_summary": r.change_summary,
        }
        for r in history
    ]

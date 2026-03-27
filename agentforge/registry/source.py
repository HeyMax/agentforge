"""Knowledge source definitions."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class SourceType(str, Enum):
    """Types of knowledge sources."""

    DOCUMENT = "document"  # Static documents, PDFs, markdown, etc.
    API = "api"  # External API endpoints
    DATABASE = "database"  # Database connections
    CUSTOM = "custom"  # User-defined source type


@dataclass
class KnowledgeSource:
    """A knowledge source that can be registered and shared across agents.

    Attributes:
        name: Human-readable name for this knowledge source.
        source_type: The type of knowledge source.
        content: The actual knowledge content (text, config dict, etc.).
        tags: Labels for categorization and permission filtering.
        metadata: Additional metadata about this source.
        source_id: Unique identifier (auto-generated).
        created_at: Timestamp of creation.
        updated_at: Timestamp of last update.
        version: Current version number.
    """

    name: str
    source_type: SourceType
    content: Any
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    source_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    version: int = 1

    def update_content(self, new_content: Any) -> None:
        """Update the content and bump version."""
        self.content = new_content
        self.version += 1
        self.updated_at = datetime.now(timezone.utc)

    def add_tags(self, *tags: str) -> None:
        """Add tags to this source."""
        for tag in tags:
            if tag not in self.tags:
                self.tags.append(tag)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "source_id": self.source_id,
            "name": self.name,
            "source_type": self.source_type.value,
            "content": self.content,
            "tags": self.tags,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "version": self.version,
        }

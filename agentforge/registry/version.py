"""Knowledge version management - track all changes to knowledge sources."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class VersionRecord:
    """A snapshot of a knowledge source at a specific version."""

    source_id: str
    version: int
    content: Any
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    change_summary: str = ""


class VersionManager:
    """Manages version history for knowledge sources.

    Keeps a full history of content changes, enabling rollback and auditing.
    """

    def __init__(self) -> None:
        # source_id -> list of VersionRecord (ordered by version)
        self._history: dict[str, list[VersionRecord]] = {}

    def record(
        self, source_id: str, version: int, content: Any, summary: str = ""
    ) -> VersionRecord:
        """Record a new version snapshot."""
        record = VersionRecord(
            source_id=source_id,
            version=version,
            content=content,
            change_summary=summary,
        )
        if source_id not in self._history:
            self._history[source_id] = []
        self._history[source_id].append(record)
        return record

    def get_history(self, source_id: str) -> list[VersionRecord]:
        """Get full version history for a source."""
        return list(self._history.get(source_id, []))

    def get_version(self, source_id: str, version: int) -> VersionRecord | None:
        """Get a specific version of a source."""
        for record in self._history.get(source_id, []):
            if record.version == version:
                return record
        return None

    def get_latest(self, source_id: str) -> VersionRecord | None:
        """Get the latest version record for a source."""
        history = self._history.get(source_id, [])
        return history[-1] if history else None

    def rollback_content(self, source_id: str, version: int) -> Any | None:
        """Get the content at a specific version (for rollback)."""
        record = self.get_version(source_id, version)
        return record.content if record else None

"""Knowledge Registry Center - the core hub for knowledge source management."""

from __future__ import annotations

from typing import Any

from agentforge.registry.source import KnowledgeSource, SourceType
from agentforge.registry.version import VersionManager


class KnowledgeRegistry:
    """Central registry for all knowledge sources.

    Provides registration, discovery, querying, and version tracking for
    knowledge sources shared across agents.

    Example:
        >>> registry = KnowledgeRegistry()
        >>> source = KnowledgeSource(
        ...     name="Product Catalog",
        ...     source_type=SourceType.DOCUMENT,
        ...     content="Our products include ...",
        ...     tags=["product", "sales"],
        ... )
        >>> registry.register(source)
        >>> results = registry.query_by_tags(["sales"])
    """

    def __init__(self) -> None:
        self._sources: dict[str, KnowledgeSource] = {}
        self._version_manager = VersionManager()
        self._tag_index: dict[str, set[str]] = {}  # tag -> set of source_ids

    @property
    def version_manager(self) -> VersionManager:
        """Access the version manager for history queries."""
        return self._version_manager

    def register(self, source: KnowledgeSource) -> str:
        """Register a knowledge source.

        Returns:
            The source_id of the registered source.
        """
        self._sources[source.source_id] = source
        self._index_tags(source)
        self._version_manager.record(
            source.source_id,
            source.version,
            source.content,
            summary="Initial registration",
        )
        return source.source_id

    def unregister(self, source_id: str) -> bool:
        """Remove a knowledge source from the registry."""
        source = self._sources.pop(source_id, None)
        if source is None:
            return False
        self._remove_tag_index(source)
        return True

    def get(self, source_id: str) -> KnowledgeSource | None:
        """Get a knowledge source by ID."""
        return self._sources.get(source_id)

    def get_by_name(self, name: str) -> KnowledgeSource | None:
        """Find a knowledge source by name (first match)."""
        for source in self._sources.values():
            if source.name == name:
                return source
        return None

    def query_by_tags(self, tags: list[str], match_all: bool = False) -> list[KnowledgeSource]:
        """Query knowledge sources by tags.

        Args:
            tags: Tags to filter by.
            match_all: If True, source must have ALL tags. If False, ANY tag matches.

        Returns:
            List of matching knowledge sources.
        """
        if not tags:
            return list(self._sources.values())

        matching_ids: set[str] | None = None
        for tag in tags:
            tag_sources = self._tag_index.get(tag, set())
            if matching_ids is None:
                matching_ids = set(tag_sources)
            elif match_all:
                matching_ids &= tag_sources
            else:
                matching_ids |= tag_sources

        if matching_ids is None:
            return []

        return [self._sources[sid] for sid in matching_ids if sid in self._sources]

    def query_by_type(self, source_type: SourceType) -> list[KnowledgeSource]:
        """Query knowledge sources by type."""
        return [s for s in self._sources.values() if s.source_type == source_type]

    def update_source(
        self, source_id: str, new_content: Any, summary: str = ""
    ) -> bool:
        """Update the content of a registered knowledge source.

        Automatically bumps version and records history.
        """
        source = self._sources.get(source_id)
        if source is None:
            return False
        source.update_content(new_content)
        self._version_manager.record(
            source_id, source.version, new_content, summary=summary
        )
        return True

    def list_all(self) -> list[KnowledgeSource]:
        """List all registered knowledge sources."""
        return list(self._sources.values())

    def list_tags(self) -> list[str]:
        """List all unique tags across all sources."""
        return list(self._tag_index.keys())

    def stats(self) -> dict[str, int]:
        """Get registry statistics."""
        return {
            "total_sources": len(self._sources),
            "total_tags": len(self._tag_index),
            "by_type": {
                st.value: len(self.query_by_type(st)) for st in SourceType
            },
        }

    def _index_tags(self, source: KnowledgeSource) -> None:
        for tag in source.tags:
            if tag not in self._tag_index:
                self._tag_index[tag] = set()
            self._tag_index[tag].add(source.source_id)

    def _remove_tag_index(self, source: KnowledgeSource) -> None:
        for tag in source.tags:
            if tag in self._tag_index:
                self._tag_index[tag].discard(source.source_id)
                if not self._tag_index[tag]:
                    del self._tag_index[tag]

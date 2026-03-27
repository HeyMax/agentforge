"""Tests for the knowledge registry module."""

from agentforge.registry.center import KnowledgeRegistry
from agentforge.registry.source import KnowledgeSource, SourceType


def test_register_and_get():
    registry = KnowledgeRegistry()
    source = KnowledgeSource(
        name="Test Source",
        source_type=SourceType.DOCUMENT,
        content="Hello world",
        tags=["test"],
    )
    sid = registry.register(source)
    assert registry.get(sid) is source


def test_get_by_name():
    registry = KnowledgeRegistry()
    source = KnowledgeSource(name="Unique Name", source_type=SourceType.API, content={})
    registry.register(source)
    assert registry.get_by_name("Unique Name") is source
    assert registry.get_by_name("Nonexistent") is None


def test_unregister():
    registry = KnowledgeRegistry()
    source = KnowledgeSource(name="To Remove", source_type=SourceType.DOCUMENT, content="x", tags=["temp"])
    sid = registry.register(source)
    assert registry.unregister(sid) is True
    assert registry.get(sid) is None
    assert registry.unregister("nonexistent") is False


def test_query_by_tags_any():
    registry = KnowledgeRegistry()
    s1 = KnowledgeSource(name="S1", source_type=SourceType.DOCUMENT, content="a", tags=["sales"])
    s2 = KnowledgeSource(name="S2", source_type=SourceType.DOCUMENT, content="b", tags=["finance"])
    s3 = KnowledgeSource(name="S3", source_type=SourceType.DOCUMENT, content="c", tags=["sales", "finance"])
    for s in [s1, s2, s3]:
        registry.register(s)

    results = registry.query_by_tags(["sales"])
    names = {s.name for s in results}
    assert "S1" in names
    assert "S3" in names
    assert "S2" not in names


def test_query_by_tags_all():
    registry = KnowledgeRegistry()
    s1 = KnowledgeSource(name="S1", source_type=SourceType.DOCUMENT, content="a", tags=["a", "b"])
    s2 = KnowledgeSource(name="S2", source_type=SourceType.DOCUMENT, content="b", tags=["a"])
    for s in [s1, s2]:
        registry.register(s)

    results = registry.query_by_tags(["a", "b"], match_all=True)
    assert len(results) == 1
    assert results[0].name == "S1"


def test_query_by_type():
    registry = KnowledgeRegistry()
    s1 = KnowledgeSource(name="Doc", source_type=SourceType.DOCUMENT, content="x")
    s2 = KnowledgeSource(name="API", source_type=SourceType.API, content="y")
    for s in [s1, s2]:
        registry.register(s)

    docs = registry.query_by_type(SourceType.DOCUMENT)
    assert len(docs) == 1
    assert docs[0].name == "Doc"


def test_update_source_versions():
    registry = KnowledgeRegistry()
    source = KnowledgeSource(name="Versioned", source_type=SourceType.DOCUMENT, content="v1")
    sid = registry.register(source)

    registry.update_source(sid, "v2", summary="Updated to v2")
    assert source.content == "v2"
    assert source.version == 2

    history = registry.version_manager.get_history(sid)
    assert len(history) == 2
    assert history[0].content == "v1"
    assert history[1].content == "v2"


def test_stats():
    registry = KnowledgeRegistry()
    registry.register(KnowledgeSource(name="A", source_type=SourceType.DOCUMENT, content="x", tags=["t1"]))
    registry.register(KnowledgeSource(name="B", source_type=SourceType.API, content="y", tags=["t2"]))

    stats = registry.stats()
    assert stats["total_sources"] == 2
    assert stats["total_tags"] == 2


def test_list_tags():
    registry = KnowledgeRegistry()
    registry.register(KnowledgeSource(name="A", source_type=SourceType.DOCUMENT, content="x", tags=["alpha", "beta"]))
    tags = registry.list_tags()
    assert "alpha" in tags
    assert "beta" in tags

from unittest.mock import Mock
from pyweb.ai_embedding_cache import EmbeddingCache

def test_contains_does_not_embed_or_count(monkeypatch):
    clock=[10]
    monkeypatch.setattr("pyweb.ai_embedding_cache.time.monotonic",lambda:clock[0])
    provider=Mock();provider.embed.return_value=[1]
    c=EmbeddingCache(provider,namespace="test",dimensions=1,ttl_seconds=5)
    assert not c.contains("a")
    c.embed("a")
    before=c.stats()
    assert c.contains("a")
    clock[0]=15
    assert not c.contains("a")
    assert c.stats()==before
    provider.embed.assert_called_once_with("a")

from unittest.mock import Mock
from pyweb.ai_embedding_cache import EmbeddingCache
import pytest

def test_expired_entries_pruned_in_bounded_batches(monkeypatch):
    clock=[0]
    monkeypatch.setattr("pyweb.ai_embedding_cache.time.monotonic",lambda:clock[0])
    provider=Mock();provider.embed.return_value=[1]
    cache=EmbeddingCache(provider,namespace="test",dimensions=1,ttl_seconds=5)
    cache.embed("a");cache.embed("b")
    clock[0]=3
    cache.embed("c")
    clock[0]=5
    assert cache.prune_expired(limit=1)==1
    assert cache.prune_expired()==1
    assert cache.prune_expired()==0
    assert cache.embed("c")==[1.0]
    assert provider.embed.call_count==3
    with pytest.raises(ValueError):cache.prune_expired(limit=True)

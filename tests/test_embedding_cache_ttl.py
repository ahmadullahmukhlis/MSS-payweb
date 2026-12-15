from unittest.mock import Mock
import pytest
from pyweb.ai_embedding_cache import EmbeddingCache

def test_ttl_refresh_and_eviction(monkeypatch):
    clock=[0]
    monkeypatch.setattr("pyweb.ai_embedding_cache.time.monotonic",lambda:clock[0])
    provider=Mock();provider.embed.side_effect=[[1],[2],[3]]
    cache=EmbeddingCache(provider,namespace="test",dimensions=1,max_entries=1,ttl_seconds=10)
    assert cache.embed("a")==[1.0]
    clock[0]=9
    assert cache.embed("a")==[1.0]
    clock[0]=10
    assert cache.embed("a")==[2.0]
    assert cache.embed("b")==[3.0]
    assert len(cache._expires)==1
    cache.clear()
    assert not cache._expires
    assert provider.embed.call_count==3

@pytest.mark.parametrize("ttl",[True,0,float("nan"),86401])
def test_invalid_ttl(ttl):
    with pytest.raises(ValueError,match="Invalid cache TTL"):
        EmbeddingCache(Mock(),namespace="test",dimensions=1,ttl_seconds=ttl)

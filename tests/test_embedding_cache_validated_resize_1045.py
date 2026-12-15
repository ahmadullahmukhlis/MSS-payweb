from unittest.mock import Mock
import pytest
from pyweb.ai_embedding_cache import EmbeddingCache

def test_resize_evicts_oldest_entries():
    provider=Mock();provider.embed.return_value=[1]
    c=EmbeddingCache(provider,namespace="test",dimensions=1,max_entries=3,ttl_seconds=60)
    for text in ("a","b","c"):c.embed(text)
    c.embed("a")
    assert c.resize(2)==1
    assert not c.contains("b")
    assert c.contains("a") and c.contains("c")
    assert c.stats()["capacity"]==2
    assert c.resize(4)==0
    with pytest.raises(ValueError):c.resize(True)

from unittest.mock import Mock
from pyweb.ai_embedding_cache import EmbeddingCache

def test_reset_preserves_cached_entries():
    p=Mock();p.embed.return_value=[1]
    c=EmbeddingCache(p,namespace="test",dimensions=1)
    c.embed("a");c.embed("a")
    assert c.reset_stats()=={"hits":1,"misses":1,"entries":1,"capacity":256}
    assert c.stats()=={"hits":0,"misses":0,"entries":1,"capacity":256}
    c.embed("a")
    assert c.stats()["hits"]==1
    assert p.embed.call_count==1

from unittest.mock import Mock
from pyweb.ai_embedding_cache import EmbeddingCache

def test_stats_count_hits_and_misses_without_exposing_inputs():
    p=Mock();p.embed.return_value=[1]
    cache=EmbeddingCache(p,namespace="test",dimensions=1,max_entries=1)
    cache.embed("private");cache.embed("private");cache.embed("other")
    assert cache.stats()=={"hits":1,"misses":2,"entries":1,"capacity":1}
    cache.clear()
    assert cache.stats()=={"hits":1,"misses":2,"entries":0,"capacity":1}

import pytest
from pyweb.ai_embedding_cache import EmbeddingCache

class Provider:
    def embed(self,text):return [10**1000]

def test_overflow_is_validation_failure():
    cache=EmbeddingCache(Provider(),namespace="test",dimensions=1)
    with pytest.raises(ValueError,match="Invalid embedding"):
        cache.embed("hello")
    assert not cache._data

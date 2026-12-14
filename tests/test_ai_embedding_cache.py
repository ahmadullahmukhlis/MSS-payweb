import pytest
from pyweb.ai_embedding_cache import EmbeddingCache
class Provider:
    def __init__(self):self.calls=[]
    def embed(self,text):self.calls.append(text);return [1,2] if text!="bad" else [float("nan"),0]
def test_cache_is_bounded_and_returns_defensive_copies():
    p=Provider();cache=EmbeddingCache(p,namespace="model-v1",dimensions=2,max_entries=1)
    first=cache.embed("a");first[0]=99
    assert cache.embed("a")==[1.0,2.0] and p.calls==["a"]
    cache.embed("b");cache.embed("a")
    assert p.calls==["a","b","a"]
    with pytest.raises(ValueError):cache.embed("bad")
    cache.clear();cache.embed("a")
    assert p.calls[-1]=="a"

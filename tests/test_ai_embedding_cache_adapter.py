from pyweb.services import Cache
from pyweb.ai_embedding_cache_adapter import CachedEmbeddings

def test_cache():
    class Provider:
        calls=0
        def embed(self,text):
            self.calls+=1
            return [1,2]
    p=Provider()
    cache=Cache()
    a=CachedEmbeddings(p,cache,model_namespace="model-v1",dimensions=2)
    assert a.embed("query")==[1,2]
    assert a.embed("query")==[1,2]
    assert p.calls==1
    b=CachedEmbeddings(p,cache,model_namespace="model-v2",dimensions=2)
    b.embed("query")
    assert p.calls==2

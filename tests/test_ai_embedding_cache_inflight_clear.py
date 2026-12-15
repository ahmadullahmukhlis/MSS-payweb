from threading import Event,Thread
from pyweb.ai_embedding_cache import EmbeddingCache

def test_clear_does_not_cache_preexisting_inflight_request():
    entered=Event();release=Event()
    class Provider:
        calls=0
        def embed(self,text):
            self.calls+=1
            if self.calls==1:
                entered.set()
                if not release.wait(5):raise RuntimeError("test timeout")
            return [float(self.calls)]
    provider=Provider();cache=EmbeddingCache(provider,namespace="test",dimensions=1)
    results=[]
    thread=Thread(target=lambda:results.append(cache.embed("hello")))
    thread.start()
    try:
        assert entered.wait(5)
        cache.clear()
    finally:
        release.set();thread.join(5)
    assert not thread.is_alive() and results==[[1.0]]
    assert cache.embed("hello")==[2.0]
    assert cache.embed("hello")==[2.0] and provider.calls==2

from pyweb.ai_embedding_cache import EmbeddingCache

def test_peek():
    class Provider:
        def embed(self,text): return [1.0,2.0]
    c=EmbeddingCache(Provider(),namespace='test',dimensions=2)
    c.embed('a')
    assert c.peek('a')==[1.,2.]

def test_forget():
    class Provider:
        def embed(self,text): return [1.0,2.0]
    c=EmbeddingCache(Provider(),namespace='test',dimensions=2)
    c.embed('a')
    assert c.forget('a') and not c.contains('a')

def test_embed_many():
    class Provider:
        def embed(self,text): return [1.0,2.0]
    c=EmbeddingCache(Provider(),namespace='test',dimensions=2)
    c.embed('a')
    assert c.embed_many(['a','b'])==[[1.,2.],[1.,2.]]

def test_contains_many():
    class Provider:
        def embed(self,text): return [1.0,2.0]
    c=EmbeddingCache(Provider(),namespace='test',dimensions=2)
    c.embed('a')
    assert c.contains_many(['a','b'])=={'a':True,'b':False}

def test_hit_rate():
    class Provider:
        def embed(self,text): return [1.0,2.0]
    c=EmbeddingCache(Provider(),namespace='test',dimensions=2)
    c.embed('a')
    assert c.embed('a') and c.hit_rate()==0.5

def test_remaining():
    class Provider:
        def embed(self,text): return [1.0,2.0]
    c=EmbeddingCache(Provider(),namespace='test',dimensions=2)
    c.embed('a')
    assert c.remaining()==255

def test_ttl():
    class Provider:
        def embed(self,text): return [1.0,2.0]
    c=EmbeddingCache(Provider(),namespace='test',dimensions=2)
    c.embed('a')
    assert c.ttl('a') is None and c.ttl('b')==0

def test_with_namespace():
    class Provider:
        def embed(self,text): return [1.0,2.0]
    c=EmbeddingCache(Provider(),namespace='test',dimensions=2)
    c.embed('a')
    assert not c.with_namespace('other').contains('a')

def test_with_capacity():
    class Provider:
        def embed(self,text): return [1.0,2.0]
    c=EmbeddingCache(Provider(),namespace='test',dimensions=2)
    c.embed('a')
    assert c.with_capacity(4).remaining()==4

def test_warm():
    class Provider:
        def embed(self,text): return [1.0,2.0]
    c=EmbeddingCache(Provider(),namespace='test',dimensions=2)
    c.embed('a')
    assert c.warm(['b'])=={'b':True}

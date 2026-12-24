import pytest
from pyweb.services import Cache
from pyweb.cache_tag_generation import TaggedCache,tagged_scope,invalidate_authorized

class RacingCache(Cache):
    def __init__(self):
        super().__init__()
        self.inject=True
    def add(self,key,value,ttl=60):
        if self.inject:
            self.inject=False
            self.put(key,"a"*32,ttl)
        return super().add(key,value,ttl)

def test_initializer_does_not_replace_concurrent_generation():
    backend=RacingCache()
    tagged=TaggedCache(backend,atomic_init=True)
    assert tagged._generation("users")=="a"*32
    assert tagged._generation("users")=="a"*32
    tagged.put(["users"],"key",1)
    assert tagged.get(["users"],"key")==1
    tagged.invalidate("users")
    assert tagged.get(["users"],"key") is None

def test_atomic_contract_and_invalid_generation():
    with pytest.raises(ValueError):TaggedCache(object(),atomic_init=True)
    tagged=TaggedCache(Cache(),atomic_init=True)
    tagged.cache.put(tagged._key(["tag","users"]),"corrupt",60)
    with pytest.raises(ValueError):tagged.get(["users"],"key")
    assert tagged_scope(tagged,"other").atomic_init is True

def test_bounded_failed_add_and_async_policy():
    class Broken(Cache):
        def add(self,*args):return False
    with pytest.raises(RuntimeError):TaggedCache(Broken(),atomic_init=True).get(["tag"],"key")
    async def policy(*args):return True
    with pytest.raises(TypeError):
        invalidate_authorized(TaggedCache(Cache()),["tag"],actor="admin",authorize=policy)

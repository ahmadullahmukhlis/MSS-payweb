from pyweb.services import Cache
from pyweb.cache_tag_generation import TaggedCache

def test_tags():
    c=TaggedCache(Cache())
    c.put(["users","active"],"a",1)
    assert c.get(["active","users"],"a")==1
    c.invalidate("users")
    assert c.get(["users","active"],"a") is None

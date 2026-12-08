from pyweb.services import Cache
from pyweb.cache_stale_refresh_policy import StaleCache

def test_stale():
    now=[0]
    c=StaleCache(Cache(),clock=lambda:now[0])
    c.put("k",None,fresh_seconds=10,stale_seconds=20)
    assert c.read("k")==("fresh",None)
    now[0]=10
    assert c.read("k")==("stale",None)
    now[0]=30
    assert c.read("k")==("miss",None)

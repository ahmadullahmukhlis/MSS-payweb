from unittest.mock import MagicMock
from pyweb.services import RedisCache

def setup_cache():
    cache=RedisCache.__new__(RedisCache);cache.prefix="tenant:";cache.client=MagicMock()
    return cache

def test_replace():
    c=setup_cache();assert c.replace("a",1)
    c.client.set.assert_called_once_with("tenant:a","1",xx=True,keepttl=True)

def test_forever():
    c=setup_cache();assert c.put_forever("a",None)
    c.client.set.assert_called_once_with("tenant:a","null")

def test_persist():
    c=setup_cache();assert c.persist("a")
    c.client.persist.assert_called_once_with("tenant:a")

def test_has_many():
    c=setup_cache();pipe=c.client.pipeline.return_value.__enter__.return_value
    pipe.execute.return_value=[1,0]
    assert c.has_many(["a","b"])=={"a":True,"b":False}

def test_touch_many():
    c=setup_cache();pipe=c.client.pipeline.return_value.__enter__.return_value
    pipe.execute.return_value=[True,False]
    assert c.touch_many(["a","b"],10)==1
    pipe.expire.assert_any_call("tenant:a",10)

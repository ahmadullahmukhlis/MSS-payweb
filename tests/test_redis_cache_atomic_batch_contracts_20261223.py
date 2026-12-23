
import pytest
from unittest.mock import MagicMock
from pyweb.services import RedisCache

@pytest.fixture
def cache(monkeypatch):
    client=MagicMock()
    monkeypatch.setattr("redis.Redis.from_url",lambda *a,**k:client)
    return RedisCache("redis://localhost"),client

def test_batch_operations(cache):
    c,client=cache
    client.set.return_value=True
    assert c.add_forever("a",1)
    client.get.return_value="1"
    assert c.get_or_fail("a")==1
    assert c.put_many_forever({"a":1,"b":2})==2
    client.mset.assert_called_once_with({"pyweb:a":"1","pyweb:b":"2"})
    pipe=client.pipeline.return_value.__enter__.return_value
    pipe.execute.return_value=[1000,-1]
    assert c.ttl_many(["a","b"])=={"a":1,"b":float("inf")}
    pipe.execute.return_value=[True,False]
    assert c.persist_many(["a","b"])==1
    assert c.present_keys(["a","b"])==("a",)
    assert c.missing_keys(["a","b"])==("b",)
    pipe.execute.return_value=["1",None]
    assert c.pull_many(["a","b"])=={"a":1,"b":None}
    client.set.return_value="1"
    assert c.swap("a",2)==1

def test_cas(cache):
    c,client=cache
    pipe=client.pipeline.return_value.__enter__.return_value
    pipe.get.return_value="1"
    pipe.execute.return_value=[True]
    assert c.compare_and_swap("a",1,2)
    pipe.watch.assert_called_with("pyweb:a")
    pipe.set.assert_called_with("pyweb:a","2",xx=True,keepttl=True)
    assert not c.compare_and_swap("a",True,2)
    with pytest.raises(ValueError):
        c.put_many_forever({"":1})

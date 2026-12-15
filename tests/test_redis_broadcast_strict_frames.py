import pytest
from pyweb.redis_broadcast import RedisSubscription

class FakePubSub:
    def __init__(self,data):self.data=data
    def get_message(self,**kwargs):
        return {"type":"message","channel":"channel","data":self.data}

@pytest.mark.parametrize("payload",['{"a":1,"a":2}','1e999','-1e999','{"nested":[1e999]}','NaN','Infinity'])
def test_invalid_nested_json_is_ignored(payload):
    raw='{"id":"'+("a"*32)+'","payload":'+payload+'}'
    assert RedisSubscription(FakePubSub(raw),"channel").receive() is None

def test_finite_nested_payload_remains_supported():
    raw='{"id":"'+("a"*32)+'","payload":{"n":1.25,"other":[false,0]}}'
    assert RedisSubscription(FakePubSub(raw),"channel").receive()["payload"]=={"n":1.25,"other":[False,0]}

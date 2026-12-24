import json
import pytest
from pyweb.redis_broadcast import RedisBroadcast
from pyweb.reverb_publish_policy import ChannelPublisher,publication_payload,publish_batch,publish_channels

class Client:
    def __init__(self):
        self.calls=[]
    def publish(self,key,raw):
        self.calls.append((key,json.loads(raw)))
        return 1

def publisher(authorize=lambda *a:True):
    client=Client()
    return ChannelPublisher(RedisBroadcast(client=client),authorize),client

@pytest.mark.parametrize("data",[{1:"bad"},{"nested":{1:"bad"}},float("nan"),"x"*65536])
def test_invalid_payload_does_not_publish(data):
    p,c=publisher()
    with pytest.raises((ValueError,TypeError)):
        p.publish("u","channel","Event",data)
    assert not c.calls

def test_batch_preflight_no_partial_publication():
    p,c=publisher()
    with pytest.raises((ValueError,TypeError)):
        publish_batch(p,"u",[("a","Event",1),("b","Event",{1:"invalid"})])
    assert not c.calls

def test_batch_authorization_and_payload_snapshot():
    value={"items":[1]}
    def auth(*args):
        value["items"].append(2)
        return True
    p,c=publisher(auth)
    publish_batch(p,"u",[("a","Event",value)])
    assert c.calls[0][1]["payload"]["data"]=={"items":[1]}

def test_denied_batch_never_publishes():
    p,c=publisher(lambda u,channel,e:channel=="a")
    with pytest.raises(PermissionError):
        publish_batch(p,"u",[("a","Event",1),("b","Event",2)])
    assert not c.calls

def test_async_policy_rejected():
    async def auth(*args):
        return True
    p,c=publisher(auth)
    with pytest.raises(TypeError):
        p.publish("u","a","Event",1)
    assert not c.calls

def test_malformed_channel_inventory():
    p,c=publisher()
    with pytest.raises(ValueError):
        publish_channels(p,"u",[[]],"Event",1)
    assert not c.calls

def test_unicode_and_snapshot():
    original={"a":["é"]}
    result=publication_payload("a","Event",original)
    original["a"].append("x")
    assert result=={"event":"Event","data":{"a":["é"]}}

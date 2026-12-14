from contextlib import contextmanager
import pytest
from pyweb.redis_broadcast import RedisBroadcast
from pyweb.reverb_subscribe_policy import subscribe_channel
class Transport(RedisBroadcast):
    def __init__(self):self.opened=0;self.closed=0;self.hook=lambda:None
    @contextmanager
    def subscribe(self,channel,**kw):
        self.opened+=1
        try:yield self
        finally:self.closed+=1
    def receive(self,timeout):
        self.hook()
        return {"id":"a"*32,"payload":{"event":"demo"}}
def test_subscription_checks_policy_before_and_after_wait():
    t=Transport();permitted=[False]
    policy=lambda u,c:u==1 and c=="room" and permitted[0]
    with pytest.raises(PermissionError):
        with subscribe_channel(t,1,"room",policy):pass
    assert t.opened==0
    permitted[0]=True
    with subscribe_channel(t,1,"room",policy) as sub:
        assert sub.receive()["payload"]["event"]=="demo"
        t.hook=lambda:permitted.__setitem__(0,False)
        with pytest.raises(PermissionError):sub.receive()
    assert t.opened==t.closed==1

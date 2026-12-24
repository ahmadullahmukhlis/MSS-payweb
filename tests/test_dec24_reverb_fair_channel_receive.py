import pytest
from pyweb.reverb_subscribe_policy import AuthorizedSubscription,receive_channels_fair

class Source:
    def __init__(self,rows):
        self.rows=iter(rows)
        self.calls=[]
    def receive(self,timeout):
        self.calls.append(timeout)
        return next(self.rows,None)

def make(name,rows,authorize=lambda *a:True):
    return AuthorizedSubscription(Source(rows),"u",name,authorize)

def test_round_robin_global_limit():
    a=make("a",[1,2,3])
    b=make("b",[4,5,6])
    result=receive_channels_fair({"a":a,"b":b},maximum=3,clock=lambda:0)
    assert result=={"events":({"channel":"a","event":1},{"channel":"b","event":4},{"channel":"a","event":2}),"reason":"limit"}
    assert len(a._subscription.calls)==2
    assert len(b._subscription.calls)==1

def test_idle_round_with_one_active_channel():
    result=receive_channels_fair({"a":make("a",[]),"b":make("b",[1,2])},clock=lambda:0)
    assert result["reason"]=="idle"
    assert [v["event"] for v in result["events"]]==[1,2]

def test_shared_deadline_bounds_receive():
    values=iter([0,0,2,3])
    a=make("a",[1])
    b=make("b",[2])
    result=receive_channels_fair({"a":a,"b":b},timeout=2,total_timeout=3,clock=lambda:next(values))
    assert result["reason"]=="deadline"
    assert a._subscription.calls==[2]
    assert b._subscription.calls==[1]

def test_revocation_before_return_denies_buffered_events():
    calls=[]
    def authorize(*args):
        calls.append(1)
        return len(calls)<4
    with pytest.raises(PermissionError):
        receive_channels_fair({"a":make("a",[1],authorize)},maximum=1,clock=lambda:0)

def test_async_authorizer_rejected():
    async def authorize(*args):
        return True
    with pytest.raises(TypeError):
        receive_channels_fair({"a":make("a",[1],authorize)})

def test_mismatched_channel_and_reversed_clock():
    with pytest.raises(ValueError):
        receive_channels_fair({"b":make("a",[])})
    ticks=iter([1,0])
    with pytest.raises(ValueError):
        receive_channels_fair({"a":make("a",[])},clock=lambda:next(ticks))

import pytest
from pyweb import webhook_replay_window as m
KEY=b"x"*32
class Leases:
    def __init__(self): self.keys=set()
    def acquire(self,key,ttl):
        if key in self.keys:return None
        self.keys.add(key)
        return "owner"

def test_task_1():
    """Generate timestamp-bound HMAC."""
    assert len(m.signing_digest(b"x",100,KEY))==64

def test_task_2():
    """Format versioned signature header."""
    assert m.signature_header(b"x",100,KEY).startswith("t=100,v1=")

def test_task_3():
    """Reject duplicate signature fields."""
    with pytest.raises(ValueError):
        m.parse_signature_header("t=100,t=101,v1="+("a"*64))

def test_task_4():
    """Compute signed timestamp age."""
    assert m.timestamp_age(100,120)==20

def test_task_5():
    """Enforce future and past timestamp window."""
    assert not m.within_window(100,50,10)

def test_task_6():
    """Verify header against raw body."""
    header=m.signature_header(b"x",100,KEY)
    assert m.verify_header(b"x",header,KEY,now=100)
    assert not m.verify_header(b"y",header,KEY,now=100)

def test_task_7():
    """Verify signing key rotation."""
    header=m.signature_header(b"x",100,KEY)
    assert m.verify_rotating_header(b"x",header,[b"y"*32,KEY],now=100)

def test_task_8():
    """Scope replay identity by provider."""
    assert m.provider_event_key("a","x")!=m.provider_event_key("b","x")

def test_task_9():
    """Claim provider-scoped replay lease."""
    l=Leases()
    assert m.claim_provider_event(l,"a","x")
    assert not m.claim_provider_event(l,"a","x")

def test_task_10():
    """Verify before claiming replay identity."""
    l=Leases()
    header=m.signature_header(b"x",100,KEY)
    assert not m.verify_and_claim(l,"a","x",b"bad",header,KEY,now=100)
    assert m.verify_and_claim(l,"a","x",b"x",header,KEY,now=100)
    assert not m.verify_and_claim(l,"a","x",b"x",header,KEY,now=100)

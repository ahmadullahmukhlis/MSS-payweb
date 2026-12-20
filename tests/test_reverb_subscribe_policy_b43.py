import pytest
from contextlib import contextmanager
from pyweb.redis_broadcast import RedisBroadcast
from pyweb.reverb_subscribe_policy import subscribe_channel
class Transport(RedisBroadcast):
    def __init__(self): self.opened=self.closed=self.reads=0;self.hook=lambda:None
    @contextmanager
    def subscribe(self,channel,**kw):
        self.opened+=1
        try: yield self
        finally: self.closed+=1
    def receive(self,timeout):
        self.reads+=1;self.hook();return timeout
def sub(t,p=lambda *a:True,**kw): return subscribe_channel(t,1,'room',p,**kw)

def test_allowed():
    t=Transport()
    with sub(t) as s: assert s.receive()==1

def test_closed_scope():
    t=Transport()
    with sub(t) as s: pass
    with pytest.raises(RuntimeError): s.receive()

def test_denied_no_open():
    t=Transport()
    with pytest.raises(PermissionError),sub(t,lambda *a:False): pass
    assert t.opened==0

def test_invalid_ready_timeout():
    t=Transport()
    with pytest.raises(ValueError),sub(t,ready_timeout=31): pass
    assert t.opened==0

def test_invalid_receive_timeout():
    t=Transport()
    with sub(t) as s:
        with pytest.raises(ValueError): s.receive(True)
    assert t.reads==0

def test_zero_timeout():
    with sub(Transport()) as s: assert s.receive(0)==0

def test_revocation_before_read():
    t=Transport();allowed=[True]
    with sub(t,lambda *a:allowed[0]) as s:
        allowed[0]=False
        with pytest.raises(PermissionError): s.receive()
    assert t.reads==0

def test_revocation_after_read():
    t=Transport();allowed=[True];t.hook=lambda:allowed.__setitem__(0,False)
    with sub(t,lambda *a:allowed[0]) as s:
        with pytest.raises(PermissionError): s.receive()

def test_cleanup_exception():
    t=Transport()
    with pytest.raises(RuntimeError),sub(t): raise RuntimeError('test')
    assert t.closed==1

def test_guest_denied():
    with pytest.raises(PermissionError),subscribe_channel(Transport(),None,'room',lambda *a:True): pass

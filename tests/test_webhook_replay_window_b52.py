import pytest
import hashlib,hmac
from pyweb.webhook_replay_window import verify,claim
S=b'k'*32
def sign(t=100):return hmac.new(S,str(t).encode()+b'.data',hashlib.sha256).hexdigest()
class Leases:
    def __init__(self):self.keys=set()
    def acquire(self,k,t):
        if k in self.keys:return None
        self.keys.add(k);return 'token'

def test_valid():
    assert verify(b'data',100,sign(),S,now=100)

def test_inclusive():
    assert verify(b'data',100,sign(),S,now=400)

def test_old():
    assert not verify(b'data',100,sign(),S,now=401)

def test_future():
    assert not verify(b'data',100,sign(),S,now=0,tolerance=99)

def test_altered():
    assert not verify(b'bad',100,sign(),S,now=100)

def test_bad_signature():
    assert not verify(b'data',100,'z'*64,S,now=100)

def test_invalid_clock():
    with pytest.raises(ValueError):verify(b'data',100,sign(),S,now=float('nan'))

def test_invalid_timestamp():
    with pytest.raises(ValueError):verify(b'data',-1,sign(),S,now=100)

def test_replay():
    l=Leases();assert claim(l,'1') and not claim(l,'1')

def test_namespace():
    l=Leases();assert claim(l,'1',namespace='a') and claim(l,'1',namespace='b') and not claim(l,'1',namespace='a')

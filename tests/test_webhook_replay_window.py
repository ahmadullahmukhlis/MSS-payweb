import hashlib,hmac
from pyweb.webhook_replay_window import verify,claim

def test_signature():
    secret=b"x"*32
    sig=hmac.new(secret,b"100.data",hashlib.sha256).hexdigest()
    assert verify(b"data",100,sig,secret,now=100)
    assert not verify(b"changed",100,sig,secret,now=100)
    assert not verify(b"data",100,sig,secret,now=1000)

def test_claim():
    class Leases:
        def __init__(self): self.keys=set()
        def acquire(self,key,ttl):
            if key in self.keys:return None
            self.keys.add(key)
            return "owner"
    leases=Leases()
    assert claim(leases,"event")
    assert not claim(leases,"event")

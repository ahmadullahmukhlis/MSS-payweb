import pytest
from pyweb.cache_expiry_jitter_adapter import JitteredCache,jitter_authorized_batch,jitter_stable_batch

class Backend:
    def __init__(self):self.calls=[]
    def put(self,*args):self.calls.append(args)

def test_batch_snapshot_and_preflight():
    backend=Backend()
    cache=JitteredCache(backend,spread=0)
    calls=[]
    with pytest.raises(ValueError):
        jitter_authorized_batch(cache,{"a":(1,10),"b":(2,)},actor="owner",authorize=lambda *args:calls.append(args))
    assert not calls and not backend.calls
    rows={"a":[1,10],"b":[2,20]}
    def authorize(actor,key):
        rows["b"][:]=[99,99]
        return True
    assert jitter_authorized_batch(cache,rows,actor="owner",authorize=authorize)=={"a":10,"b":20}
    assert backend.calls==[("a",1,10),("b",2,20)]
    with pytest.raises(ValueError):jitter_stable_batch(cache,{"a":"xx"})

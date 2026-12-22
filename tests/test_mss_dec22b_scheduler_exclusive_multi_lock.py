from pyweb import scheduler_lease_overlap_guard as m
import pytest
class Leases:
    def __init__(self):self.keys=set()
    def acquire(self,k,ttl):
        if k in self.keys:return None
        self.keys.add(k);return k
    def release(self,k,t):self.keys.remove(k)
def guard():return m.ExclusiveCallback(Leases(),'a',lambda:1)

def test_exclusive_lock_inventory():
    assert len(m.exclusive_lock_inventory([guard()]))==1

def test_exclusive_lock_keys():
    assert m.exclusive_lock_keys([guard()])==('scheduler-overlap:a',)

def test_exclusive_lock_scope():
    assert hasattr(m.exclusive_lock_scope([guard()]),'__enter__')

def test_exclusive_lock_run():
    assert m.exclusive_lock_run([guard()],lambda:2)==2

def test_exclusive_lock_run_authorized():
    assert m.exclusive_lock_run_authorized([guard()],lambda:2,actor=1,authorize=lambda *v:True)==2

def test_exclusive_lock_policy():
    assert m.exclusive_lock_policy([guard()])=={'scheduler-overlap:a':300}

def test_exclusive_lock_minimum_ttl():
    assert m.exclusive_lock_minimum_ttl([guard()])==300

def test_exclusive_lock_require_ttl():
    assert len(m.exclusive_lock_require_ttl([guard()],300))==1

def test_exclusive_lock_digest():
    assert len(m.exclusive_lock_digest([guard()]))==64

def test_exclusive_lock_verify():
    assert len(m.exclusive_lock_verify([guard()],m.exclusive_lock_digest([guard()])))==1

def test_release_on_partial_failure():
    leases=Leases();a=m.ExclusiveCallback(leases,'a',lambda:None);b=m.ExclusiveCallback(leases,'b',lambda:None)
    leases.acquire(b.key,300)
    with pytest.raises(RuntimeError):
        with m.exclusive_lock_scope([a,b]):pass
    assert leases.keys=={b.key}

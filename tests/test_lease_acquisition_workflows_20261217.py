import pytest
from pyweb import distributed_lease_context_manager as m
class Leases:
    def __init__(self,blocked=()):self.blocked=set(blocked);self.held={};self.released=[]
    def acquire(self,k,t):
        if k in self.blocked or k in self.held:return None
        self.held[k]=k+"-token";return self.held[k]
    def release(self,k,t):
        assert self.held.pop(k)==t;self.released.append(k)

def test_validate_lease():
    with pytest.raises(ValueError):m.validate_lease("a",True)

def test_validate_keys():
    assert m.validate_keys(["b","a"],30)==("a","b")

def test_try_lease():
    assert m.try_lease(Leases(["a"]),"a") is None

def test_require_lease():
    with pytest.raises(m.LeaseUnavailable):m.require_lease(Leases(["a"]),"a")

def test_multi_lease_scope():
    l=Leases(["b"])
    with pytest.raises(m.LeaseUnavailable):
        with m.multi_lease_scope(l,["b","a"]):pass
    assert l.released==["a"]

def test_run_leased():
    assert m.run_leased(Leases(),"a",lambda:2)==2

def test_run_multi_leased():
    l=Leases();assert m.run_multi_leased(l,["b","a"],lambda:len(l.held))==2 and l.released==["b","a"]

def test_run_if_available():
    assert m.run_if_available(Leases(["a"]),"a",lambda:1)=={"executed":False}

def test_lease_key():
    assert m.lease_key("jobs","a").startswith("jobs:")

def test_lease_plan():
    assert m.lease_plan(["b","a"])["count"]==2

from pyweb.distributed_lease_context_manager import *
class Leases:
    def __init__(self): self.active={}
    def acquire(self,key,ttl):
        if key in self.active: return None
        self.active[key]="owner"; return "owner"
    def release(self,key,token):
        if self.active.get(key)==token: del self.active[key]; return True
        return False
def retry_scope_test():
    ls=Leases()
    with lease_retry_scope(ls,"a") as token: assert token=="owner"
    return not ls.active
def release_test():
    ls=Leases(); tokens=lease_try_many(ls,["a","b"]); lease_release_many(ls,tokens); return not ls.active
def optional_test():
    ls=Leases();ls.acquire("b",30)
    with lease_optional_many_scope(ls,["a","b"]) as tokens: assert tokens is None
    return set(ls.active)=={"b"}
def authorized_test():
    with lease_authorized_scope(Leases(),"a",actor="u",authorize=lambda *a:True) as token: return token=="owner"

def test_lease_acquire_retry():
    assert lease_acquire_retry(Leases(),"x")=="owner"

def test_lease_retry_scope():
    assert retry_scope_test()

def test_lease_run_retry():
    assert lease_run_retry(Leases(),"x",lambda t:t)=="owner"

def test_lease_try_many():
    assert lease_try_many(Leases(),["b","a"])=={"a":"owner","b":"owner"}

def test_lease_release_many():
    assert release_test()

def test_lease_optional_many_scope():
    assert optional_test()

def test_lease_run_optional_many():
    assert lease_run_optional_many(Leases(),["a"],lambda t:len(t))=={"executed":True,"result":1}

def test_lease_scoped_key():
    assert lease_scoped_key("jobs","a","b")!=lease_scoped_key("jobs","a:b")

def test_lease_authorized_scope():
    assert authorized_test()

def test_lease_run_authorized():
    assert lease_run_authorized(Leases(),"a",lambda t:t,actor="a",authorize=lambda a,k:a==k)=="owner"

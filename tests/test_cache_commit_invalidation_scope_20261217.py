import pytest
from pyweb import cache_transactional_invalidation_plan as m
from unittest.mock import patch
class Cache:
    def __init__(self):self.removed=[]
    def forget(self,k):self.removed.append(k)
class Session:
    def __init__(self):self.root=object()
    def in_transaction(self):return True
    def in_nested_transaction(self):return False
    def get_transaction(self):return self.root

def test_normalize_keys():
    assert m.normalize_keys(["a","a"])==("a",)

def test_merge_keys():
    assert m.merge_keys(["a"],["a","b"])==("a","b")

def test_require_root():
    s=Session();assert m.require_root(s) is s.root

def test_plan_invalidation():
    assert m.plan_invalidation(Session(),["a"])["keys"]==("a",)

def test_plan_is_current():
    s=Session();p=m.plan_invalidation(s,["a"]);s.root=object();assert not m.plan_is_current(s,p)

def test_apply_keys():
    c=Cache();assert m.apply_keys(c,["a"])["completed"]==("a",) and c.removed==["a"]

def test_retry_failed_keys():
    assert m.retry_failed_keys(Cache(),{"failed":("a",)})["completed"]==("a",)

def test_require_invalidation():
    with pytest.raises(RuntimeError):m.require_invalidation({"failed":("a",)})

def test_managed_invalidation():
    s=Session();c=Cache()
    with patch.object(m.event,"listen") as listen,patch.object(m.event,"remove") as remove:
        with m.managed_invalidation(s,c,["a"]) as report:
            callback=listen.call_args.args[2];callback(s);callback(s)
            assert report["committed"] and c.removed==["a"]
        remove.assert_called_once_with(s,"after_commit",callback)

def test_invalidation_status():
    assert m.invalidation_status({"committed":False,"failed":()})=="not-committed"

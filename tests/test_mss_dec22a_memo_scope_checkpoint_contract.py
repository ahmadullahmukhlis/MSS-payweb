import pytest
from pyweb.cache_bounded_memoization_scope import MemoScope
@pytest.fixture
def scope():
    s=MemoScope(limit=4);s.set("a",1);return s

def test_checkpoint(scope):
    assert scope.checkpoint()=={"limit":4,"values":{"a":1}}

def test_restore(scope):
    assert scope.restore({"limit":4,"values":{"b":2}}).get("b")==2

def test_require_many(scope):
    assert scope.require_many(["a"])=={"a":1}

def test_merge_disjoint(scope):
    assert scope.merge_disjoint(MemoScope())==0

def test_report(scope):
    assert scope.report()["remaining"]==3

def test_remember_checked(scope):
    assert scope.remember_checked("b",lambda:2,lambda v:v==2)==2

def test_remember_checked_many(scope):
    assert scope.remember_checked_many({"b":lambda:2},lambda k,v:v==2)=={"b":2}

def test_retain(scope):
    assert scope.retain([])==1

def test_changed_keys(scope):
    assert scope.changed_keys({"a":2,"b":3})==("a","b")

def test_reserve_capacity(scope):
    assert scope.reserve_capacity(2)==1

def test_failed_validation_does_not_cache(scope):
    with pytest.raises(ValueError): scope.remember_checked("b",lambda:2,lambda v:False)
    assert not scope.contains("b")

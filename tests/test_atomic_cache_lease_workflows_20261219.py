import pytest
from pyweb import cache_atomic as m
from unittest.mock import Mock
def cache():
    c=Mock();c.lock.return_value=Mock();return c

def test_validate_names():
    assert m.validate_names(["a","a"])==("a",)

def test_lease_key():
    c=Mock(prefix="p:");assert m.lease_key(c,"a").startswith("p:lock:")

def test_require_lock():
    c=cache();c.lock.return_value=None
    with pytest.raises(m.LockUnavailable):m.require_lock(c,"a")

def test_hold_many():
    from contextlib import nullcontext
    c=cache();c.hold.side_effect=lambda n,t:nullcontext(n)
    with m.hold_many(c,["b","a"]) as locks:assert list(locks)==["a","b"]

def test_require_renewal():
    l=Mock();l.renew.return_value=False
    with pytest.raises(m.LockUnavailable):m.require_renewal(l,10)

def test_tag_selection():
    c=cache();m.tag_selection(c,["a","a"]);c.tags.assert_called_once_with("a")

def test_tagged_lookup():
    t=Mock();t.get.side_effect=lambda k,d:None if k=="a" else d
    assert m.tagged_lookup(t,["a","b"])=={"a":None}

def test_tagged_put_many():
    t=Mock();assert m.tagged_put_many(t,{"a":1})==1

def test_tagged_forget_many():
    t=Mock();t.forget.return_value=True;assert m.tagged_forget_many(t,["a"])==("a",)

def test_run_locked():
    from contextlib import nullcontext
    c=cache();c.hold.return_value=nullcontext("lease");assert m.run_locked(c,"a",lambda l:l)=="lease"

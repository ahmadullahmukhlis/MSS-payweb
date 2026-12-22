from pyweb import cache_lease_ownership as m
from datetime import datetime,timezone,timedelta
import pytest
now=datetime(2026,1,1,tzinfo=timezone.utc)
ttl=timedelta(seconds=10)
def store():
    s=m.LocalLeaseStore();return s,s.acquire_many(['a','b'],now,ttl)
def tokens(rows): return {k:v.token for k,v in rows.items()}

def test_lease_token_inventory():
    assert len(m.lease_token_inventory(store()[1]))==2

def test_lease_expiry_inventory():
    assert m.lease_expiry_inventory(store()[1])['a']==now+ttl

def test_lease_owns_many():
    assert _owns()

def test_lease_require_ownership():
    assert _require()

def test_lease_acquire_required():
    assert len(m.lease_acquire_required(m.LocalLeaseStore(),['a'],now,ttl))==1

def test_lease_renew_required():
    assert _renew()['a'].expires_at==now+ttl

def test_lease_release_required():
    assert _release()

def test_lease_scope():
    assert _scope()

def test_lease_guarded_operation():
    assert m.lease_guarded_operation(m.LocalLeaseStore(),['a'],now,ttl,lambda r:len(r))==1

def test_lease_remaining_report():
    assert m.lease_remaining_report(store()[0],['a','c'],now)=={'a':ttl,'c':timedelta(0)}

def _owns():
    s,r=store();return m.lease_owns_many(s,tokens(r),now)
def _require():
    s,r=store();return m.lease_require_ownership(s,tokens(r),now)
def _renew():
    s,r=store();return m.lease_renew_required(s,tokens(r),now,ttl)
def _release():
    s,r=store();return m.lease_release_required(s,tokens(r))
def _scope():
    s=m.LocalLeaseStore()
    with m.lease_scope(s,['a'],now,ttl): assert s.active('a',now)
    return not s.active('a',now)

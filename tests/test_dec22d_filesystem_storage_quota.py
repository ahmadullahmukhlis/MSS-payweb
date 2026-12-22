import pytest
from pyweb.filesystem_storage_quota import *
def make():
    clock=[0];return TimedQuotaReservations(StorageQuota(10),clock=lambda:clock[0]),clock
def test_prune():
    q,t=make();k=q.reserve(5,ttl=1);t[0]=1;assert q.prune_expired()==(k,)
def test_reserve():
    q,_=make();assert q.reserve(5) and q.remaining()==5
def test_cancel():
    q,_=make();assert q.cancel(q.reserve(5)) and q.remaining()==10
def test_commit():
    q,t=make();k=q.reserve(5,ttl=1);t[0]=2
    with pytest.raises(RuntimeError):q.commit(k,1)
def test_renew():
    q,t=make();k=q.reserve(5,ttl=2);t[0]=1;assert q.renew(k,5)==6
def test_expiry():
    q,_=make();assert q.expires_in(q.reserve(5,ttl=2))==2
def test_pending():
    q,t=make();q.reserve(5,ttl=1);t[0]=1;assert q.pending()==0
def test_inventory():
    q,_=make();q.reserve(5,ttl=2);assert q.lease_inventory()==({"bytes":5,"expires_in":2},)
def test_next():
    q,_=make();q.reserve(1,ttl=2);assert q.next_expiry()==2
def test_resize():
    q,t=make();q.reserve(5,ttl=1);t[0]=2;assert q.resize(3).limit==3

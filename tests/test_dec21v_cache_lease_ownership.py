from datetime import datetime,timezone,timedelta
from pyweb.cache_lease_ownership import LocalLeaseStore
T=datetime(2026,1,1,tzinfo=timezone.utc);D=timedelta(seconds=1)
def test_active():
    s=LocalLeaseStore();s.acquire("a",T,D);assert s.active("a",T) and not s.active("a",T+D)
def test_owns():
    s=LocalLeaseStore();l=s.acquire("a",T,D);assert s.owns("a",l.token,T)
def test_remaining():
    s=LocalLeaseStore();s.acquire("a",T,D);assert s.remaining("a",T)==D
def test_prune():
    s=LocalLeaseStore();s.acquire("a",T,D);assert s.prune(T+D)==("a",)
def test_inventory():
    s=LocalLeaseStore();s.acquire("a",T,D);assert s.inventory(T)=={"a":T+D}
def test_acquire_many():
    s=LocalLeaseStore();s.acquire("a",T,D);assert s.acquire_many(["a","b"],T,D) is None and not s.active("b",T)
def test_release_many():
    s=LocalLeaseStore();rows=s.acquire_many(["a","b"],T,D)
    assert not s.release_many({"a":rows["a"].token,"b":"wrong"}) and s.active("a",T)
    assert s.release_many({k:v.token for k,v in rows.items()})
def test_renew_many():
    s=LocalLeaseStore();rows=s.acquire_many(["a","b"],T,D)
    assert s.renew_many({k:v.token for k,v in rows.items()},T,D*2)["a"].expires_at==T+D*2
def test_count(): assert LocalLeaseStore().active_count(T)==0
def test_report(): assert LocalLeaseStore().lease_report(T)=={"active":0,"next_expiry":None}

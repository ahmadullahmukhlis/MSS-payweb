import pytest
from datetime import datetime,timezone,timedelta
from pyweb.filesystem_retention_plan import RetentionPolicy
T=datetime(2026,1,1,tzinfo=timezone.utc);P=RetentionPolicy(timedelta(seconds=10));N=T+timedelta(seconds=10);R=[("a",T,False),("b",T,True)]
def test_remaining(): assert P.remaining(T,T).total_seconds()==10
def test_doc(): assert P.as_dict()=={"lifetime_microseconds":10000000}
def test_load(): assert P.from_dict(P.as_dict())==P
def test_inventory():
    with pytest.raises(ValueError): P.inventory([R[0],R[0]])
def test_report(): assert P.report(R,N)["a"]["eligible"]
def test_due(): assert P.due(R,N)==("a",)
def test_protected(): assert P.protected(R)==("b",)
def test_next(): assert P.next_deadline(R,T)==N
def test_batch(): assert P.batch(R,N,limit=1)==("a",)
def test_confirm():
    assert P.confirmed_batch(R,N,["a"],authorize=lambda k:True)==("a",)
    with pytest.raises(PermissionError): P.confirmed_batch(R,N,["b"],authorize=lambda k:True)

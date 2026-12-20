import pytest
from datetime import datetime,timedelta,timezone
from pyweb.cache_lease_ownership import LocalLeaseStore
def test_lease():
    s=LocalLeaseStore()
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    d=timedelta(seconds=10)
    a=s.acquire("job",t,d)
    assert a is not None
    assert s.acquire("job",t,d) is None
    assert not s.release("job","wrong")
    assert s.renew("job",a.token,t+d/2,d).expires_at==t+d+d/2
    b=s.acquire("job",t+2*d,d)
    assert b.token!=a.token and not s.release("job",a.token)
    assert s.release("job",b.token)
    with pytest.raises(ValueError): s.acquire("job",t,timedelta(0))

from pyweb.database import Database
from pyweb.distributed import Lease,Leases

def test_lease_renewal_is_owner_and_expiry_fenced(monkeypatch):
    clock=[100]
    monkeypatch.setattr("pyweb.distributed.time.time",lambda:clock[0])
    db=Database("sqlite:///:memory:")
    Lease.__table__.create(db.engine)
    leases=Leases(db)
    owner=leases.acquire("work",10)
    assert not leases.renew("work","other",20)
    clock[0]=105
    assert leases.renew("work",owner,20)
    clock[0]=110
    assert leases.acquire("work",10) is None
    clock[0]=125
    assert not leases.renew("work",owner,20)
    assert leases.acquire("work",10)!=owner
    db.engine.dispose()

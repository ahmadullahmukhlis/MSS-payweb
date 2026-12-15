from pyweb.database import Database
from pyweb.distributed import Lease,Leases
def test_active_lease_ownership(monkeypatch):
    clock=[100]
    monkeypatch.setattr("pyweb.distributed.time.time",lambda:clock[0])
    db=Database("sqlite:///:memory:")
    Lease.__table__.create(db.engine)
    leases=Leases(db)
    owner=leases.acquire("work",5)
    assert leases.owns("work",owner)
    assert not leases.owns("work","other")
    clock[0]=105
    assert not leases.owns("work",owner)
    db.engine.dispose()

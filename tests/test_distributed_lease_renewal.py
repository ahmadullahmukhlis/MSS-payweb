from pyweb.database import Database
from pyweb.distributed import Lease,Leases
from pyweb.distributed_lease_renewal import renew

def test_renew():
    db=Database("sqlite://")
    Lease.__table__.create(db.engine)
    with db.transaction() as s:s.add(Lease(key="k",owner="a",expires=20))
    l=Leases(db)
    assert not renew(l,"k","b",10,clock=lambda:10)
    assert renew(l,"k","a",30,clock=lambda:10)
    assert not renew(l,"k","a",30,clock=lambda:40)


import pytest
from pyweb.database import Database
from pyweb.distributed import Leases,Lease

def test_scoped_leases():
    db=Database("sqlite://")
    Lease.__table__.create(db.engine)
    try:
        leases=Leases(db)
        with leases.holding("a",60) as owner:
            assert leases.require_owner("a",owner)
            assert leases.owns_many({"a":owner,"b":"wrong"})=={"a":True,"b":False}
            assert leases.held_keys(["a","b"])==("a",)
            assert leases.free_keys(["a","b"])==("b",)
            assert leases.remaining_many(["a","b"])["a"]>0
            assert set(leases.active_page()["items"])=={"a"}
            assert leases.run_if_all_acquired(["a","b"],60,lambda _:None)==(False,None)
        assert not leases.locked("a")
        with leases.holding_many(["a","b"],60) as owners:
            assert leases.renew_all(owners,120)
            assert not leases.renew_all({"a":owners["a"],"b":"wrong"},120)
        assert leases.active_count()==0
        assert leases.run_if_all_acquired(["a","b"],60,lambda owners:len(owners))==(True,2)
        assert leases.active_count()==0
    finally:
        db.dispose()

def test_release_on_error():
    db=Database("sqlite://")
    Lease.__table__.create(db.engine)
    try:
        leases=Leases(db)
        with pytest.raises(RuntimeError):
            with leases.holding("a",60):
                raise RuntimeError("failure")
        assert not leases.locked("a")
    finally:
        db.dispose()

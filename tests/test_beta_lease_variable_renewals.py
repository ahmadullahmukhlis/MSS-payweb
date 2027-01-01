from pyweb.database import Database
from pyweb.distributed import Lease, Leases


def test_variable_renewals_are_atomic():
    db = Database("sqlite://")
    try:
        Lease.__table__.create(db.engine)
        leases = Leases(db)
        owners = leases.acquire_many(["a", "b"], 60)
        assert owners is not None
        assert leases.renew_all_for({"a": (owners["a"], 120), "b": ("wrong", 180)}) is False
        assert leases.owned_remaining_many(owners)["a"] <= 60
        assert leases.renew_all_for({"a": (owners["a"], 120), "b": (owners["b"], 180)}) is True
        result = leases.owned_remaining_many(owners)
        assert 60 < result["a"] <= 120
        assert 120 < result["b"] <= 180
    finally:
        db.engine.dispose()

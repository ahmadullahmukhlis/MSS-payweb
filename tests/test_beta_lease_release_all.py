from pyweb.database import Database
from pyweb.distributed import Lease, Leases


def test_release_all_rolls_back_when_one_owner_is_wrong():
    db = Database("sqlite://")
    try:
        Lease.__table__.create(db.engine)
        leases = Leases(db)
        owners = leases.acquire_many(["a", "b"], 60)
        assert owners is not None
        assert leases.release_all({"a": owners["a"], "b": "incorrect"}) is False
        assert leases.owns_many(owners) == {"a": True, "b": True}
        assert leases.release_all(owners) is True
        assert leases.locked_many(["a", "b"]) == {"a": False, "b": False}
    finally:
        db.engine.dispose()

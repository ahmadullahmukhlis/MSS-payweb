from pyweb.database import Database
from pyweb.distributed import Lease, Leases


def test_owned_remaining_reports_only_matching_live_leases():
    db = Database("sqlite://")
    try:
        Lease.__table__.create(db.engine)
        leases = Leases(db)
        owners = leases.acquire_many(["a", "b"], 60)
        result = leases.owned_remaining_many({"a": owners["a"], "b": "wrong", "missing": "wrong"})
        assert 0 < result["a"] <= 60
        assert result["b"] is None
        assert result["missing"] is None
        assert leases.owned_remaining_many({}) == {}
    finally:
        db.engine.dispose()

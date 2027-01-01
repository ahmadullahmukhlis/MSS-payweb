from pyweb.database import Database
from pyweb.distributed import Lease, Leases


def test_lease_snapshot_distinguishes_states_and_redacts_owners():
    db = Database("sqlite://")
    try:
        Lease.__table__.create(db.engine)
        leases = Leases(db)
        assert leases.acquire("held", 60)
        with db.transaction() as session:
            session.add(Lease(key="expired", owner="secret", expires=1))
        snapshot = leases.lease_snapshot(["missing", "held", "expired"])
        assert snapshot["missing"] == {"state": "missing", "remaining": 0}
        assert snapshot["expired"] == {"state": "expired", "remaining": 0}
        assert snapshot["held"]["state"] == "held"
        assert 0 < snapshot["held"]["remaining"] <= 60
        assert set(snapshot["held"]) == {"state", "remaining"}
        assert leases.lease_snapshot([]) == {}
    finally:
        db.engine.dispose()

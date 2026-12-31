import pytest
from pyweb.database import Database
from pyweb.distributed import Broadcast, BroadcastBus


def test_has_after_uses_metadata_not_payload():
    db = Database("sqlite://")
    try:
        Broadcast.__table__.create(db.engine)
        bus = BroadcastBus(db)
        with db.transaction() as session:
            row = Broadcast.create(session, channel="events", payload="invalid JSON", created=1)
            identity = row.id
        assert bus.has_after("events", 0) is True
        assert bus.has_after("events", identity) is False
        assert bus.has_after("different", 0) is False
        with pytest.raises(ValueError):
            bus.has_after("events", True)
    finally:
        db.engine.dispose()

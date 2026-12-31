import pytest
from pyweb.database import Database
from pyweb.distributed import Broadcast, BroadcastBus


@pytest.mark.parametrize("raw", ['{"a":1,"a":2}', '1e999', '"\\ud800"'])
def test_replay_rejects_invalid_stored_payload(raw):
    db = Database("sqlite://")
    try:
        Broadcast.__table__.create(db.engine)
        with db.transaction() as session:
            Broadcast.create(session, channel="events", payload=raw, created=1)
        bus = BroadcastBus(db)
        assert bus.has_after("events")
        with pytest.raises(ValueError):
            bus.poll("events")
        with pytest.raises(ValueError):
            bus.poll_latest("events")
        with pytest.raises(ValueError):
            bus.poll_channels({"events": 0})
    finally:
        db.engine.dispose()

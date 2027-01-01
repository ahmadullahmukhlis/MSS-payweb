import pytest
from pyweb.database import Database
from pyweb.distributed import Broadcast, BroadcastBus


def test_grouped_channel_metadata():
    db = Database("sqlite://")
    try:
        Broadcast.__table__.create(db.engine)
        bus = BroadcastBus(db)
        first = bus.publish("a", 1)
        other = bus.publish("b", 2)
        last = bus.publish("a", 3)
        assert bus.channel_metadata(["missing", "a", "b"]) == {
            "missing": {"count": 0, "earliest_id": None, "latest_id": None},
            "a": {"count": 2, "earliest_id": first, "latest_id": last},
            "b": {"count": 1, "earliest_id": other, "latest_id": other},
        }
        assert bus.channel_metadata([]) == {}
        with pytest.raises(ValueError):
            bus.channel_metadata(["a", "a"])
    finally:
        db.engine.dispose()

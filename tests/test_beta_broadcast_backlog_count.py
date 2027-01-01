import pytest
from pyweb.database import Database
from pyweb.distributed import Broadcast, BroadcastBus


def test_counts_after_channel_specific_cursors():
    db = Database("sqlite://")
    try:
        Broadcast.__table__.create(db.engine)
        bus = BroadcastBus(db)
        first = bus.publish("a", 1)
        bus.publish("b", 2)
        bus.publish("a", 3)
        assert bus.count_after_many({"a": first, "b": 0, "missing": 0}) == {
            "a": 1, "b": 1, "missing": 0,
        }
        assert bus.count_after_many({}) == {}
        with pytest.raises(ValueError):
            bus.count_after_many({"a": True})
    finally:
        db.engine.dispose()

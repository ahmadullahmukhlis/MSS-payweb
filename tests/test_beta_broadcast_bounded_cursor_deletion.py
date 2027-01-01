from pyweb.database import Database
from pyweb.distributed import Broadcast, BroadcastBus


def test_bounded_cursor_deletion_preserves_unacknowledged_messages():
    db = Database("sqlite://")
    try:
        Broadcast.__table__.create(db.engine)
        bus = BroadcastBus(db)
        bus.publish("a", 1)
        bus.publish("b", 2)
        cursor = bus.publish("a", 3)
        latest = bus.publish("a", 4)
        assert bus.delete_through_batch("a", cursor, limit=1) == {"removed": 1, "more": True}
        assert bus.delete_through_batch("a", cursor, limit=1) == {"removed": 1, "more": False}
        assert bus.latest_id("a") == latest
        assert bus.channel_count("b") == 1
    finally:
        db.engine.dispose()

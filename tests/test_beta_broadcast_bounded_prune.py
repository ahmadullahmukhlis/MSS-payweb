import time
from pyweb.database import Database
from pyweb.distributed import Broadcast, BroadcastBus


def test_bounded_prune_preserves_other_channels_and_live_messages():
    db = Database("sqlite://")
    try:
        Broadcast.__table__.create(db.engine)
        with db.transaction() as session:
            for channel in ("a", "a", "a", "b"):
                Broadcast.create(session, channel=channel, payload="1", created=1)
        bus = BroadcastBus(db)
        bus.publish("a", 2)
        assert bus.prune_channel_batch("a", 60, limit=2) == {"removed": 2, "more": True}
        assert bus.prune_channel_batch("a", 60, limit=2) == {"removed": 1, "more": False}
        assert bus.channel_count("a") == 1
        assert bus.channel_count("b") == 1
    finally:
        db.engine.dispose()

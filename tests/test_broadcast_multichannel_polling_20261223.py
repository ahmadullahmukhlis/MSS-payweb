
from pyweb.database import Database
from pyweb.distributed import BroadcastBus,Broadcast

def test_multi_channel_operations():
    db=Database("sqlite://")
    Broadcast.__table__.create(db.engine)
    try:
        bus=BroadcastBus(db)
        ids=bus.publish_channels({"a":{"x":1},"b":{"x":2}})
        assert bus.poll_channels({"a":0,"b":0})==[{"id":ids["a"],"channel":"a","payload":{"x":1}},{"id":ids["b"],"channel":"b","payload":{"x":2}}]
        page=bus.poll_channels_page({"a":0,"b":0},limit=1)
        assert page["has_more"] and page["cursors"]=={"a":ids["a"],"b":0}
        assert bus.count_after("a")==1
        assert bus.get_message("b",ids["a"]) is None
        assert bus.get_message("a",ids["a"])["payload"]=={"x":1}
        assert bus.latest_cursors(["a","b","c"])=={"a":ids["a"],"b":ids["b"],"c":0}
        assert bus.channel_bounds("a")== (ids["a"],ids["a"])
        assert not bus.delete_message("b",ids["a"])
        assert bus.delete_message("a",ids["a"])
        assert bus.delete_cursors({"b":ids["b"]})=={"b":1}
        bus.publish("b",{})
        assert bus.clear_channel("b")==1
    finally:
        db.dispose()

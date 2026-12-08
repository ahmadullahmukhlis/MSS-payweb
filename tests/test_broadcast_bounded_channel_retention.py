from pyweb.database import Database
from pyweb.distributed import Broadcast,BroadcastBus
from pyweb.broadcast_bounded_channel_retention import prune_channel

def test_prune():
    db=Database("sqlite://")
    Broadcast.__table__.create(db.engine)
    bus=BroadcastBus(db)
    bus.publish("a",{})
    bus.publish("b",{})
    assert prune_channel(bus,"a",before=9999999999)=={"selected":1,"deleted":0}
    assert prune_channel(bus,"a",before=9999999999,confirmed=True)["deleted"]==1
    assert len(bus.poll("b"))==1

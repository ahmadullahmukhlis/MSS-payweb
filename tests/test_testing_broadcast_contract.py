import pytest
from pyweb.database import Database
from pyweb.distributed import Broadcast,BroadcastBus
from pyweb.testing_broadcast_contract import assert_broadcast,assert_no_broadcast

def test_contract():
    db=Database("sqlite://")
    Broadcast.__table__.create(db.engine)
    bus=BroadcastBus(db)
    assert_no_broadcast(bus,"orders")
    id=bus.publish("orders",{"id":1})
    assert assert_broadcast(bus,"orders",0,{"id":1})==id
    assert_no_broadcast(bus,"orders",id)
    with pytest.raises(AssertionError):assert_broadcast(bus,"orders",0,{"id":2})

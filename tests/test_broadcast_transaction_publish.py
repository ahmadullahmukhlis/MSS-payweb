import pytest
from pyweb.database import Database
from pyweb.distributed import Broadcast,BroadcastBus
from pyweb.broadcast_transaction_publish import publish_in_transaction

def test_rollback():
    db=Database("sqlite://")
    Broadcast.__table__.create(db.engine)
    with pytest.raises(RuntimeError):
        with db.transaction() as s:
            publish_in_transaction(s,"orders",{"id":1})
            raise RuntimeError("rollback")
    assert BroadcastBus(db).poll("orders")==[]
    with db.transaction() as s:
        publish_in_transaction(s,"orders",{"id":2})
    assert BroadcastBus(db).poll("orders")[0]["payload"]=={"id":2}

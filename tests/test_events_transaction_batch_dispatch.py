import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.events_transaction_batch_dispatch import enqueue_events
def test_events():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    q=Queue(db)
    q.register("consume",lambda p:None)
    with db.transaction() as s:
        with pytest.raises(KeyError):enqueue_events(q,[("created",{}),("unknown",{})],{"created":"consume"},session=s)
        assert Job.query(s).count()==0
        assert len(enqueue_events(q,[("created",{"id":1})],{"created":"consume"},session=s))==1

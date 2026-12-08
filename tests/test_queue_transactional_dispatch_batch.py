import pytest
from pyweb.database import Database
from pyweb.queue import Job,Queue
from pyweb.queue_transactional_dispatch_batch import dispatch_batch

def test_batch():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    q=Queue(db)
    q.register("x",lambda p:None)
    with db.transaction() as s:
        with pytest.raises(ValueError):dispatch_batch(q,[("x",{},0),("bad",{},0)],session=s)
        assert Job.query(s).count()==0
        assert len(dispatch_batch(q,[("x",{},0),("x",{},2)],session=s))==2

import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_job_dispatch_contract import dispatch_checked
def test_checked():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    q=Queue(db)
    q.register("sample",lambda p:None)
    with pytest.raises(ValueError):dispatch_checked(q,"sample",{"data":"long"},max_bytes=2)
    with db.transaction() as s:assert Job.query(s).count()==0
    assert dispatch_checked(q,"sample",{"id":1})

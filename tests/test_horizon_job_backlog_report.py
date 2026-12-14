import pytest
from pyweb import Database
from pyweb.queue import Queue,Job
from pyweb.horizon_job_backlog import job_backlog

def test_due_work_and_authorization():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    queue=Queue(db)
    for name in ("mail","billing","empty"):queue.register(name,lambda payload:None)
    try:
        with db.transaction() as s:
            for name,state,available in [("mail","pending",80),("mail","pending",120),
                ("mail","running",10),("mail","done",1),("billing","pending",10)]:
                s.add(Job(name=name,state=state,payload="{}",available=available))
        mail,empty=job_backlog(queue,1,["mail","empty"],lambda *args:True,now=100)
        assert mail["pending"]==2 and mail["due"]==1 and mail["oldest_due_seconds"]==20
        assert mail["running"]==1 and empty["due"]==0
        with pytest.raises(PermissionError):job_backlog(queue,1,["billing"],lambda *args:False)
        with pytest.raises(ValueError):job_backlog(queue,1,["mail","mail"],lambda *args:True)
    finally:db.engine.dispose()

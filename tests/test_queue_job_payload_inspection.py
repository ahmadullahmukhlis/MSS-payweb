from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_job_payload_inspection import inspect_job

def test_inspect():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    q=Queue(db)
    q.register("sample",lambda _:None)
    identity=q.dispatch("sample",{"secret":"test"})
    assert inspect_job(q,identity,actor="guest",authorize=lambda *a:False) is None
    result=inspect_job(q,identity,actor="admin",authorize=lambda *a:True)
    assert result["state"]=="pending" and "payload" not in result
    assert inspect_job(q,identity,actor="admin",authorize=lambda *a:True,include_payload=True)["payload"]=={"secret":"test"}

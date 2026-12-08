from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_pending_reschedule import reschedule

def test_reschedule():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    q=Queue(db)
    q.register("example",lambda p:None)
    identity=q.dispatch("example")
    assert not reschedule(q,identity,100,actor="guest",authorize=lambda *a:False)
    assert reschedule(q,identity,100,actor="admin",authorize=lambda *a:True)
    with db.transaction() as s:assert s.get(Job,identity).available==100

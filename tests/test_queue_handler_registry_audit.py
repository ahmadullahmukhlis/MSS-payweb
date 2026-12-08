from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_handler_registry_audit import unregistered_jobs

def test_audit():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    q=Queue(db)
    q.register("known",lambda _:None)
    q.dispatch("known")
    with db.transaction() as s:s.add(Job(name="missing",payload="null",available=1,state="pending"))
    assert unregistered_jobs(q)=={"missing":1}

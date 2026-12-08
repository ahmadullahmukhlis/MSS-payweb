from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_job_cancellation import cancel

def test_cancel():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    q=Queue(db)
    q.register("job",lambda p:None)
    id=q.dispatch("job")
    assert not cancel(q,id,authorize=lambda *a:False,actor="u")
    assert cancel(q,id,authorize=lambda *a:True,actor="admin")
    assert not cancel(q,id,authorize=lambda *a:True,actor="admin")

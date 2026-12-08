from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_authorized_failed_job_retry import retry_failed
def test_retry():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    q=Queue(db)
    with db.transaction() as s:identity=Job.create(s,name="sample",payload="null",state="failed",available=0).id
    assert not retry_failed(q,identity,"guest",lambda a,j:False)
    assert retry_failed(q,identity,"admin",lambda a,j:True)
    assert not retry_failed(q,identity,"admin",lambda a,j:True)

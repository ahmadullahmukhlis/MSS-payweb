from pyweb.database import Database
from pyweb.queue import Job,Queue
from pyweb.queue_backlog_observability import snapshot

def test_backlog():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    q=Queue(db)
    with db.transaction() as s:
        s.add_all([Job(name="x",payload="{}",state="pending",available=80),Job(name="x",payload="{}",state="pending",available=120),Job(name="x",payload="{}",state="running",available=70,lease_until=90)])
    result=snapshot(q,clock=lambda:100)
    assert result["counts"]=={"pending":2,"running":1}
    assert result["oldest_ready_age_seconds"]==20
    assert result["expired_leases"]==1

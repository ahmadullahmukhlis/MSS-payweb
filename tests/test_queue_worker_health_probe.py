from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.queue_worker_health_probe import lease_health

def test_health():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    q=Queue(db)
    assert lease_health(q,clock=lambda:100)["healthy"]
    with db.transaction() as s:
        s.add(Job(name="x",payload="{}",state="running",available=1,lease_until=99))
    assert lease_health(q,clock=lambda:100)=={"healthy":False,"expired":1,"missing":0}

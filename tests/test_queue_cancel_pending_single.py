from pyweb.database import Database
from pyweb.queue import Queue,Job

def test_cancel_standalone_job_only():
    db=Database("sqlite:///:memory:")
    Job.__table__.create(db.engine)
    q=Queue(db);q.register("work",lambda payload:None)
    job=q.dispatch("work")
    assert q.cancel(job) is True
    assert q.cancel(job) is False
    with db.transaction() as s:
        s.add(Job(name="work",payload="null",state="pending",available=0,group_id="a"*32))
        s.flush()
        grouped=s.query(Job).filter_by(group_id="a"*32).one().id
    assert q.cancel(grouped) is False
    assert q.stats()=={"cancelled":1,"pending":1}
    db.engine.dispose()

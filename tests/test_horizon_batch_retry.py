import pytest
from pyweb import Database
from pyweb.queue import Job,Queue
from pyweb.horizon_batch_retry import retry_failed_jobs
def test_batch_retry_is_atomic_and_excludes_groups():
    db=Database("sqlite://");Job.__table__.create(db.engine)
    q=Queue(db);q.register("mail",lambda p:None)
    try:
        with db.transaction() as s:
            s.add_all([Job(id=i,name="mail",payload="{}",state="failed",attempts=3,available=1,error="old",group_id="g" if i==3 else None) for i in (1,2,3)])
        with pytest.raises(PermissionError):retry_failed_jobs(q,1,[1,2],lambda u,i,n:i==1)
        with pytest.raises(PermissionError):retry_failed_jobs(q,1,[1,3],lambda *a:True)
        with db.transaction() as s:assert s.get(Job,1).state=="failed"
        assert retry_failed_jobs(q,1,[2,1],lambda *a:True,now=100)=={"retried":[1,2]}
        with db.transaction() as s:
            row=s.get(Job,1);assert row.state=="pending" and row.attempts==0 and row.error is None and row.available==100
            assert s.get(Job,3).state=="failed"
    finally:db.engine.dispose()

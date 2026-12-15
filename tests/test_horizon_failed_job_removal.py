import pytest
from pyweb import Database
from pyweb.queue import Queue,Job
from pyweb.horizon_failed_job_removal import forget_failed_jobs

def test_removal_requires_all_selected_jobs_to_be_failed_standalone_and_authorized():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    queue=Queue(db)
    try:
        with db.transaction() as s:
            for i,state,group in [(1,"failed",None),(2,"failed",None),(3,"pending",None),(4,"failed","group")]:
                s.add(Job(id=i,name="work",payload="{}",state=state,available=1,group_id=group))
        with pytest.raises(PermissionError):forget_failed_jobs(queue,1,[1,2],lambda a,i,n:i==1)
        with pytest.raises(PermissionError):forget_failed_jobs(queue,1,[1,3],lambda *a:True)
        with pytest.raises(PermissionError):forget_failed_jobs(queue,1,[1,4],lambda *a:True)
        with db.transaction() as s:assert s.query(Job).count()==4
        assert forget_failed_jobs(queue,1,[2,1],lambda *a:True)=={"removed":2}
        with db.transaction() as s:assert {row.id for row in s.query(Job)}=={3,4}
    finally:db.engine.dispose()

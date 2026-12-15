import pytest
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.horizon_job_page import job_page
def test_scoped_page_excludes_payload_and_other_states():
    db=Database("sqlite://");Job.__table__.create(db.engine)
    queue=Queue(db)
    for name in ("mail","private"):queue.register(name,lambda p:None)
    try:
        with db.transaction() as s:
            for i,name,state in [(1,"mail","failed"),(2,"private","failed"),(3,"mail","failed"),(4,"mail","pending")]:
                s.add(Job(id=i,name=name,state=state,payload="secret",error="private error",available=1))
        with pytest.raises(PermissionError):job_page(queue,1,["mail","private"],lambda u,n:n=="mail")
        first=job_page(queue,1,["mail"],lambda *a:True,limit=1)
        assert first["next_after"]==1 and first["jobs"][0]["id"]==1
        assert "secret" not in str(first) and "error" not in first["jobs"][0]
        second=job_page(queue,1,["mail"],lambda *a:True,after=1)
        assert [r["id"] for r in second["jobs"]]==[3]
    finally:db.engine.dispose()

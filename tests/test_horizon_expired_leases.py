import pytest
from pyweb import Database
from pyweb.queue import Queue,Job
from pyweb.horizon_expired_leases import expired_leases

def test_expired_running_jobs_only():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    q=Queue(db)
    for name in ("mail","private"):q.register(name,lambda p:None)
    try:
        with db.transaction() as s:
            for name,state,expiry in [("mail","running",99),("mail","running",101),("mail","done",1),("mail","running",100),("private","running",1)]:
                s.add(Job(name=name,state=state,lease_until=expiry,lease_token="secret",payload="secret",available=1))
        r=expired_leases(q,1,["mail"],lambda *a:True,limit=1,now=100)
        assert r["jobs"]==[{"id":1,"name":"mail","attempts":0,"expired_seconds":1}]
        assert expired_leases(q,1,["mail"],lambda *a:True,after=r["next_after"],now=100)["jobs"][0]["id"]==4
        with pytest.raises(PermissionError):expired_leases(q,1,["private"],lambda *a:False)
    finally:db.engine.dispose()

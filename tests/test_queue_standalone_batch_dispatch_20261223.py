
from datetime import datetime,timezone,timedelta
import time
import pytest
from pyweb.database import Database
from pyweb.queue import Job,Queue

def test_batch_dispatch_and_inventory():
    db=Database("sqlite://")
    Job.__table__.create(db.engine)
    try:
        q=Queue(db)
        q.register("mail",lambda payload:None)
        a,b=q.dispatch_many([("mail",{"id":1},0),("mail",{"id":2},3600)])
        c,=q.dispatch_each("mail",[{"id":3}])
        d,=q.dispatch_many_at([("mail",None,datetime.now(timezone.utc)+timedelta(hours=2))])
        assert q.registered_job_count()==4
        assert q.state_counts_for(["mail","unknown"])=={"mail":{"pending":4},"unknown":{}}
        assert q.ready_ids(now=int(time.time()))==(a,c)
        assert q.delayed_ids(now=int(time.time()))==(b,d)
        assert q.cancel(a)
        assert q.terminal_ids()==(a,)
        assert q.missing_job_ids([a,99999])==(99999,)
        assert q.require_job_statuses([a])[a]["state"]=="cancelled"
        with pytest.raises(LookupError):
            q.require_job_statuses([99999])
        with pytest.raises(ValueError):
            q.dispatch_many([("mail",{},0),("unknown",{},0)])
        assert q.registered_job_count()==4
    finally:
        db.dispose()

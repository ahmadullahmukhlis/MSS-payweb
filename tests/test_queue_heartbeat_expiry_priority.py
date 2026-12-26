from datetime import datetime,timedelta,timezone
from pyweb.queue_worker_heartbeat_state import WorkerHeartbeat,heartbeat_refresh_plan

def test_refresh_priority():
    now=datetime(2026,1,1,tzinfo=timezone.utc)
    s=lambda n:timedelta(seconds=n)
    rows=[WorkerHeartbeat("fresh",now,s(100)),WorkerHeartbeat("near",now,s(5)),WorkerHeartbeat("expired",now-s(20),s(10))]
    report=heartbeat_refresh_plan(rows,now,lead=s(10),limit=1)
    assert report=={"selected":("expired",),"due":2,"deferred":1,"expired":("expired",)}

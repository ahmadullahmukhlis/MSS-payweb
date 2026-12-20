import pytest
from datetime import datetime,timezone,timedelta
from pyweb.queue_worker_heartbeat_state import WorkerHeartbeat
def test_heartbeat():
    now=datetime(2026,1,1,tzinfo=timezone.utc)
    h=WorkerHeartbeat("w1",now,timedelta(seconds=10))
    assert h.is_alive(now)
    assert not h.is_alive(now+timedelta(seconds=10))
    assert h.age(now-timedelta(seconds=1))==timedelta(0)
    assert h.expires_at()==now+timedelta(seconds=10)
    with pytest.raises(ValueError): WorkerHeartbeat("",now,timedelta(seconds=10))

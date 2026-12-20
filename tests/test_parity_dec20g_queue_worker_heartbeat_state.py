from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
import pytest
from pyweb.queue_worker_heartbeat_state import WorkerHeartbeat

def test_heartbeat_dst():
    zone=ZoneInfo("America/New_York")
    start=datetime(2026,3,8,1,30,tzinfo=zone)
    now=datetime(2026,3,8,3,30,tzinfo=zone)
    state=WorkerHeartbeat("worker",start,timedelta(hours=2))
    assert state.age(now)==timedelta(hours=1)
    assert state.is_alive(now)
    assert state.renew(now).age(now)==timedelta(0)
    with pytest.raises(ValueError):state.renew(start-timedelta(days=1))

import pytest
from datetime import datetime,timedelta,timezone
from pyweb.scheduler_run_result import RunResult
def test_result():
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    r=RunResult(t,t+timedelta(seconds=5),"success")
    assert r.elapsed_seconds==5
    assert r.succeeded
    assert r.as_dict()["started"]==t.isoformat()
    assert not RunResult(t,t,"failure").succeeded
    with pytest.raises(ValueError): RunResult(t,t-timedelta(seconds=1),"success")

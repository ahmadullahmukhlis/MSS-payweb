from datetime import datetime,timedelta,timezone
import pytest
from pyweb.scheduler_run_result import RunResult

def test_round_trip():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    result=RunResult(start,start+timedelta(seconds=5),"success")
    assert RunResult.from_dict(result.as_dict())==result
    with pytest.raises(ValueError):RunResult.from_dict({**result.as_dict(),"elapsed_seconds":6})

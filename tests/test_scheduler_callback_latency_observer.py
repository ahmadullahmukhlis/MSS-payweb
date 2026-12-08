import pytest
from pyweb.scheduler_callback_latency_observer import observed_callback
def test_observation():
    records=[]
    times=iter([1,3])
    assert observed_callback(lambda:42,records.append,name="report",clock=lambda:next(times))()==42
    assert records==[{"name":"report","status":"completed","duration_seconds":2}]
    def fail():raise ValueError("example")
    with pytest.raises(ValueError):observed_callback(fail,records.append,name="failed",clock=lambda:0)()
    assert records[-1]["status"]=="failed"

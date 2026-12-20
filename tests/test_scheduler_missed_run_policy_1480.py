import pytest
from datetime import datetime,timedelta,timezone
from pyweb.scheduler_missed_run_policy import missed_runs
def test_runs():
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    d=timedelta(minutes=1)
    assert missed_runs(t,t-d,d)==()
    assert missed_runs(t,t+2*d,d)==(t,t+d,t+2*d)
    assert missed_runs(t,t+2*d,d,limit=1)==(t,)
    assert missed_runs(t,t+2*d,d,policy="latest")== (t+2*d,)
    assert missed_runs(t,t,d,policy="skip")==()
    with pytest.raises(ValueError): missed_runs(t,t,timedelta(0))

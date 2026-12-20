import pytest
from datetime import datetime,timedelta,timezone
from pyweb.scheduler_interval_alignment import aligned_run
def test_alignment():
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    d=timedelta(minutes=5)
    assert aligned_run(t,t-d,d)==t
    assert aligned_run(t,t,d)==t+d
    assert aligned_run(t,t,d,inclusive=True)==t
    assert aligned_run(t,t+timedelta(minutes=6),d)==t+2*d
    with pytest.raises(ValueError): aligned_run(t,t,timedelta(0))

import pytest
from datetime import datetime,timedelta,timezone
from pyweb.scheduler_bounded_jitter import jittered_run
def test_jitter():
    t=datetime(2026,1,1,tzinfo=timezone.utc)
    assert jittered_run("a",t,0)==t
    assert t<=jittered_run("a",t,60)<=t+timedelta(seconds=60)
    assert jittered_run("a",t,60)==jittered_run("a",t,60)
    assert jittered_run("a",t,60)==jittered_run("a",t.astimezone(timezone(timedelta(hours=1))),60)
    with pytest.raises(ValueError): jittered_run("a",t,-1)

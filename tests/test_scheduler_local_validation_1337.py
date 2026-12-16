import pytest
from pyweb.services import Scheduler

def test_local_scheduler_rejects_invalid_configuration():
    scheduler=Scheduler()
    for interval,callback in [(True,lambda:None),(float("nan"),lambda:None),(0,lambda:None),(1,None)]:
        with pytest.raises(ValueError):scheduler.every(interval,callback)
    assert scheduler.jobs==[]
    fn=lambda:None
    assert scheduler.every(1,fn) is fn

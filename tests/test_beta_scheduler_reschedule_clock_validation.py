import pytest
from pyweb.services import Scheduler


def test_schedule_invalid_interval_does_not_modify_existing_job():
    scheduler=Scheduler()
    callback=lambda:None
    scheduler.every(60,callback)
    for interval in (10**1000,True,0,float("nan")):
        with pytest.raises(ValueError,match="Invalid interval"):
            scheduler.reschedule(callback,interval)
        with pytest.raises(ValueError,match="Invalid schedule"):
            scheduler.every_if_missing(interval,callback)
    assert scheduler.intervals(callback)==(60,)
    assert scheduler.due_count(0)==1
    for clock in (-1,True,float("nan"),"now"):
        with pytest.raises(ValueError,match="Invalid clock"):
            scheduler.due_count(clock)

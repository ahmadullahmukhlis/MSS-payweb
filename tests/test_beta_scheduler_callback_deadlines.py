import pytest
from pyweb.services import Scheduler

def test_deadlines():
    scheduler = Scheduler()
    a = lambda: None
    scheduler.schedule_after(2, a, now=10)
    scheduler.schedule_after(4, a, now=10)
    assert scheduler.deadlines(a) == (12, 14)
    assert scheduler.deadlines(lambda: None) == ()
    with pytest.raises(ValueError):
        scheduler.deadlines(None)

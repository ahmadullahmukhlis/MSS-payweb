import pytest
from pyweb.services import Scheduler

def test_schedule_many_after():
    scheduler = Scheduler()
    a = lambda: None
    b = lambda: None
    with pytest.raises(ValueError):
        scheduler.schedule_many_after([(5, a), (0, b)], now=10)
    assert scheduler.count() == 0
    assert scheduler.schedule_many_after([(5, a), (10, b)], now=10) == (a, b)
    assert scheduler.due_callbacks(14) == ()
    assert scheduler.due_callbacks(15) == (a,)
    assert scheduler.due_callbacks(20) == (a, b)

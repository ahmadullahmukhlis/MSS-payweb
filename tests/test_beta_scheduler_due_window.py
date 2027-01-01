import pytest
from pyweb.services import Scheduler

def test_due_window():
    scheduler = Scheduler()
    a = lambda: None
    b = lambda: None
    scheduler.schedule_after(5, a, now=10)
    scheduler.schedule_after(10, b, now=10)
    assert scheduler.callbacks_due_between(15, 19) == (a,)
    assert scheduler.callbacks_due_between(15, 20) == (a, b)
    with pytest.raises(ValueError):
        scheduler.callbacks_due_between(20, 15)

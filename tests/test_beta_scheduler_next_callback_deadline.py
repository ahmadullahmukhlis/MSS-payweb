import pytest
from pyweb.services import Scheduler

def test_next_due_for():
    scheduler = Scheduler()
    a = lambda: None
    b = lambda: None
    scheduler.schedule_after(10, a, now=100)
    scheduler.schedule_after(5, a, now=100)
    scheduler.every(1, b)
    assert scheduler.next_due_for(a) == 105
    assert scheduler.next_due_for(b) == 0
    scheduler.forget(a)
    assert scheduler.next_due_for(a) is None
    with pytest.raises(ValueError):
        scheduler.next_due_for(None)

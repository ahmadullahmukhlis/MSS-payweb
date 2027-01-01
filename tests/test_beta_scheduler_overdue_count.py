import pytest
from pyweb.services import Scheduler

def test_overdue_count():
    scheduler = Scheduler()
    scheduler.schedule_after(5, lambda: None, now=10)
    scheduler.schedule_after(10, lambda: None, now=10)
    assert scheduler.overdue_count(15) == 0
    assert scheduler.overdue_count(20) == 1
    assert scheduler.overdue_count(21) == 2
    assert scheduler.overdue_count(21, grace=1) == 1
    with pytest.raises(ValueError):
        scheduler.overdue_count(21, grace=-1)

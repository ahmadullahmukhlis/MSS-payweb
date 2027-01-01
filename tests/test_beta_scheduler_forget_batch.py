import pytest
from pyweb.services import Scheduler

def test_forget_many():
    scheduler = Scheduler()
    a = lambda: None
    b = lambda: None
    c = lambda: None
    scheduler.every(10, a)
    scheduler.every(20, a)
    scheduler.every(30, b)
    with pytest.raises(ValueError):
        scheduler.forget_many([a, a])
    assert scheduler.count() == 3
    assert scheduler.forget_many([a, c]) == (2, 0)
    assert scheduler.count() == 1
    assert scheduler.scheduled(b)

import pytest
from pyweb.services import Scheduler


def test_reschedule_many():
    scheduler = Scheduler()
    a = lambda: None
    b = lambda: None
    scheduler.every(10, a)
    scheduler.every(20, a)
    scheduler.every(30, b)
    assert scheduler.reschedule_many([(a, 5), (b, 8)]) == (2, 1)
    assert scheduler.intervals(a) == (5, 5)
    assert scheduler.intervals(b) == (8,)
    with pytest.raises(ValueError):
        scheduler.reschedule_many([(a, 7), (b, 0)])
    assert scheduler.intervals(a) == (5, 5)
    with pytest.raises(ValueError):
        scheduler.reschedule_many([(a, 1), (a, 2)])

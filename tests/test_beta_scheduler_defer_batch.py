import pytest
from pyweb.services import Scheduler


def test_defer_many():
    scheduler = Scheduler()
    a = lambda: None
    b = lambda: None
    scheduler.every(10, a)
    scheduler.every(20, a)
    scheduler.every(30, b)
    assert scheduler.defer_many([(a, 15), (b, 20)]) == (2, 1)
    assert scheduler.due_callbacks(15) == (a, a)
    with pytest.raises(ValueError):
        scheduler.defer_many([(a, 0), (b, -1)])
    assert scheduler.due_callbacks(15) == (a, a)
    with pytest.raises(ValueError):
        scheduler.defer_many([(a, 1), (a, 2)])

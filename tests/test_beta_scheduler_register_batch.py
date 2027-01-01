import pytest
from pyweb.services import Scheduler


def test_every_many():
    scheduler = Scheduler()
    a = lambda: None
    b = lambda: None
    with pytest.raises(ValueError):
        scheduler.every_many([(10, a), (0, b)])
    assert scheduler.count() == 0
    assert scheduler.every_many([(10, a), (20, b)]) == (a, b)
    assert scheduler.intervals(a) == (10,)
    assert scheduler.intervals(b) == (20,)
    assert scheduler.every_many([]) == ()

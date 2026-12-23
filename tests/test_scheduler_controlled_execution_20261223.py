import pytest
from pyweb.services import Scheduler

@pytest.fixture
def scheduler():
    s = Scheduler()
    return s


def test_every_minutes(scheduler):
    assert scheduler.every_minutes(2, print) is print and scheduler.intervals(print) == (120,)

def test_every_hours(scheduler):
    assert scheduler.every_hours(2, print) is print and scheduler.intervals(print) == (7200,)

def test_every_days(scheduler):
    assert scheduler.every_days(2, print) is print and scheduler.intervals(print) == (172800,)

def test_every_if_missing(scheduler):
    assert scheduler.every_if_missing(2, print) and not scheduler.every_if_missing(3, print)

def test_schedule_after(scheduler):
    assert scheduler.schedule_after(5, print, now=10) is print and scheduler.next_due() == 15

def test_delay_until(scheduler):
    assert scheduler.every(5, print) is print and scheduler.delay_until(print, now=10, seconds=3) == 1 and scheduler.next_due() == 13

def test_due_callbacks(scheduler):
    assert scheduler.schedule_after(3, print, now=10) is print and scheduler.due_callbacks(13) == (print,)

def test_seconds_until_next(scheduler):
    assert scheduler.schedule_after(3, print, now=10) is print and scheduler.seconds_until_next(11) == 2

def test_tick_bounded(scheduler):
    assert scheduler.tick_bounded(now=1, maximum=1) == 0

def test_forget_all(scheduler):
    assert scheduler.every(1, print) is print and scheduler.forget_all([print]) == 1

def test_bounded_executes_only_one(scheduler):
    seen = []
    scheduler.every(5, lambda: seen.append(1))
    scheduler.every(5, lambda: seen.append(2))
    assert scheduler.tick_bounded(now=10, maximum=1) == 1
    assert seen == [1]
    assert scheduler.tick_bounded(now=10, maximum=1) == 1
    assert seen == [1, 2]

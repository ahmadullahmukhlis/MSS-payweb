import pytest
from pyweb.services import Scheduler

def test_once_after():
    scheduler = Scheduler()
    calls = []
    token = scheduler.once_after(5, lambda: calls.append(1), now=10)
    assert scheduler.scheduled(token)
    scheduler.tick(now=14)
    assert calls == []
    scheduler.tick(now=15)
    scheduler.tick(now=30)
    assert calls == [1]
    assert not scheduler.scheduled(token)

def test_cancel_one_shot():
    scheduler = Scheduler()
    calls = []
    token = scheduler.once_after(1, lambda: calls.append(1), now=0)
    assert scheduler.forget(token) == 1
    scheduler.tick(now=2)
    assert calls == []

def test_failed_job_is_not_retried():
    scheduler = Scheduler()
    def fail():
        raise RuntimeError("failed")
    token = scheduler.once_after(1, fail, now=0)
    with pytest.raises(RuntimeError):
        scheduler.tick(now=1)
    assert not scheduler.scheduled(token)

@pytest.mark.parametrize("delay", [0, -1, True, float("inf")])
def test_invalid_delay(delay):
    scheduler = Scheduler()
    with pytest.raises(ValueError):
        scheduler.once_after(delay, lambda: None, now=0)
    assert scheduler.count() == 0

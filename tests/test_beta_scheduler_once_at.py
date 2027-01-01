import pytest
from pyweb.services import Scheduler

def test_once_at():
    scheduler = Scheduler()
    calls = []
    handle = scheduler.once_at(12, lambda: calls.append(1), now=10)
    assert scheduler.scheduled(handle)
    scheduler.tick(now=11)
    assert calls == []
    scheduler.tick(now=12)
    scheduler.tick(now=13)
    assert calls == [1]
    assert not scheduler.scheduled(handle)
    with pytest.raises(ValueError):
        scheduler.once_at(-1, lambda: None, now=10)

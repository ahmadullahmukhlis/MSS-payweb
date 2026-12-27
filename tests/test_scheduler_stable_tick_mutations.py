import pytest
from pyweb.services import Scheduler

def test_tick_defers_new_registrations():
    scheduler = Scheduler()
    seen = []
    def late():
        seen.append("late")
    def first():
        seen.append("first")
        scheduler.every(1, late)
    scheduler.every(10, first)
    scheduler.tick(now=0)
    assert seen == ["first"]
    scheduler.tick(now=1)
    assert seen == ["first", "late"]

def test_tick_skips_removed_registration_without_skipping_survivors():
    scheduler = Scheduler()
    seen = []
    def removed():
        seen.append("removed")
    def first():
        seen.append("first")
        scheduler.forget(first)
        scheduler.forget(removed)
    scheduler.every(1, first)
    scheduler.every(1, removed)
    scheduler.every(1, lambda: seen.append("survivor"))
    scheduler.tick(now=0)
    assert seen == ["first", "survivor"]

@pytest.mark.parametrize("now", [-1, float("nan"), float("inf"), True, "1"])
def test_tick_rejects_invalid_clocks(now):
    scheduler = Scheduler()
    scheduler.every(1, lambda: pytest.fail("Unexpected execution"))
    with pytest.raises(ValueError):
        scheduler.tick(now=now)
    assert scheduler.next_due() == 0

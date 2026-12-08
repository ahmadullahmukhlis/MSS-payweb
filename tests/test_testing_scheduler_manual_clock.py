import pytest
from pyweb.testing_scheduler_manual_clock import ManualClock

def test_clock():
    class Scheduler:
        def tick(self,now):return now
    clock=ManualClock(100)
    assert clock.tick(Scheduler())==100
    clock.advance(30)
    assert clock.tick(Scheduler())==130
    with pytest.raises(ValueError):clock.advance(-1)

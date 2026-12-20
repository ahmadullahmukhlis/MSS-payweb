import pytest
from concurrent.futures import ThreadPoolExecutor
from pyweb.testing_scheduler_manual_clock import ManualClock

def test_start():
    assert ManualClock(7)()==7

def test_advance():
    c=ManualClock(7);assert c.advance(3)==10

def test_advance_to():
    c=ManualClock();assert c.advance_to(7)==7

def test_same_time():
    assert ManualClock(7).advance_to(7)==7

def test_rewind():
    c=ManualClock(7)
    with pytest.raises(ValueError):c.advance_to(6)
    assert c()==7

def test_overflow():
    c=ManualClock(2**63-1)
    with pytest.raises(ValueError):c.advance(1)
    assert c()==2**63-1

def test_negative():
    with pytest.raises(ValueError):ManualClock().advance(-1)

def test_bool():
    with pytest.raises(ValueError):ManualClock(True)

def test_tick():
    class Scheduler:
        def tick(self,now):return now
    assert ManualClock(3).tick(Scheduler())==3

def test_concurrent():
    c=ManualClock()
    with ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(lambda _:c.advance(1),range(100)))
    assert c()==100

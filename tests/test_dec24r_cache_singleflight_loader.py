from concurrent.futures import ThreadPoolExecutor
from threading import Barrier,Event
import time
import pytest
from pyweb.cache_singleflight_loader import SingleFlight

def test_two_thread_cycle_fails_without_deadlock():
    flight=SingleFlight()
    ready=Barrier(2,timeout=2)
    def load(key,other):
        def leader():
            ready.wait()
            return flight.load(other,lambda:None,timeout=2)
        return flight.load(key,leader)
    with ThreadPoolExecutor(max_workers=2) as pool:
        a=pool.submit(load,"a","b")
        b=pool.submit(load,"b","a")
        for future in (a,b):
            with pytest.raises(RuntimeError,match="Cyclic"):future.result(timeout=3)
    assert flight.statistics()["pending"]==0
    assert flight.load("a",lambda:7)==7

def test_capacity_timeout_and_coalescing():
    flight=SingleFlight(maximum=1,max_waiters=1)
    ready=Event();release=Event()
    def loader():
        ready.set()
        assert release.wait(3)
        return 5
    with ThreadPoolExecutor(max_workers=2) as pool:
        leader=pool.submit(flight.load,"a",loader)
        try:
            assert ready.wait(2)
            with pytest.raises(OverflowError):flight.load("b",lambda:0)
            with pytest.raises(TimeoutError):flight.load("a",lambda:0,timeout=0)
            follower=pool.submit(flight.load,"a",lambda:0)
            deadline=time.monotonic()+2
            while not flight.statistics()["waiting"] and time.monotonic()<deadline:time.sleep(.001)
            assert flight.statistics()["waiting"]==1
            with pytest.raises(OverflowError):flight.load("a",lambda:0)
        finally:release.set()
        assert leader.result(timeout=2)==follower.result(timeout=2)==5
    assert flight.statistics()=={"started":1,"joined":2,"failed":0,"pending":0,"waiting":0}

def test_invalid_admission_and_recursion():
    flight=SingleFlight()
    with pytest.raises(RuntimeError):flight.load("a",lambda:flight.load("a",lambda:0))
    with pytest.raises(ValueError):flight.load("a",lambda:0,timeout=True)
    with pytest.raises(ValueError):SingleFlight(maximum=0)
    assert flight.statistics()["failed"]==1

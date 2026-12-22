import pytest
from pyweb.queue_worker_capacity_policy import *
def registry():return CapacityReservations(WorkerCapacity(3,1))
def test_running():
    r=registry();r.acquire(2);assert r.running()==2
def test_available():assert registry().available()==2
def test_acquire():
    r=registry();assert r.acquire(2) and r.acquire() is None
def test_release():
    r=registry();t=r.acquire();assert r.release(t) and not r.release(t)
def test_resize():
    r=registry();r.acquire(2)
    with pytest.raises(RuntimeError):r.resize(WorkerCapacity(1))
def test_require():
    with pytest.raises(RuntimeError):registry().require_acquire(3)
def test_lease():
    r=registry()
    with pytest.raises(ValueError):
        with r.lease():raise ValueError()
    assert r.running()==0
def test_execute():assert registry().execute(lambda:42)==42
def test_report():assert registry().report()["available"]==2
def test_owns():
    r=registry();t=r.acquire();assert r.owns(t)

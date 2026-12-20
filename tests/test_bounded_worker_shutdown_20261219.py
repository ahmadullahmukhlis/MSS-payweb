import pytest
from pyweb import queue_worker_shutdown_loop as m
from types import SimpleNamespace
def queue(values):
    rows=iter(values)
    return SimpleNamespace(once=lambda:next(rows,False))

def test_validate_worker_limits():
    with pytest.raises(ValueError):m.validate_worker_limits(1,2,1)

def test_stop_requested():
    with pytest.raises(ValueError):m.stop_requested(lambda:1)

def test_run_bounded():
    assert m.run_bounded(queue([True]),lambda:False,max_polls=2,max_jobs=1,pause=lambda _:None)["reason"]=="jobs"

def test_run_until_idle():
    assert m.run_until_idle(queue([True,False]),lambda:False)=={"jobs":1,"reason":"idle"}

def test_combine_stop():
    assert m.combine_stop(lambda:False,lambda:True)()

def test_deadline_stop():
    times=iter([0,5]);assert m.deadline_stop(5,clock=lambda:next(times))()

def test_worker_report():
    assert m.worker_report({"polls":2,"jobs":1,"idle":1,"reason":"polls"})["utilization"]==0.5

def test_run_timed():
    times=iter([1,3]);assert m.run_timed(queue([]),lambda:True,clock=lambda:next(times))["seconds"]==2

def test_require_idle():
    with pytest.raises(RuntimeError):m.require_idle({"reason":"jobs"})

def test_drain_checked():
    assert m.drain_checked(queue([]),lambda:False)["jobs"]==0

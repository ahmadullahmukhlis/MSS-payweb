import pytest
from pyweb import queue_worker_bounded_drain as m
class Queue:
    def __init__(self,n):self.n=n
    def once(self):
        if not self.n:return False
        self.n-=1;return True

def test_validate_drain_bounds():
    with pytest.raises(ValueError):
        m.validate_drain_bounds(1,float("nan"))

def test_drain_until():
    assert m.drain_until(Queue(2),stop=lambda:True)["reason"]=="stopped"

def test_drain_observed():
    seen=[];m.drain_observed(Queue(2),on_processed=seen.append);assert seen==[1,2]

def test_drain_with_elapsed():
    assert m.drain_with_elapsed(Queue(0),clock=lambda:0)["elapsed_seconds"]==0

def test_is_idle():
    assert m.is_idle({"reason":"idle"})

def test_budget_exhausted():
    assert m.budget_exhausted({"reason":"deadline"})

def test_require_idle():
    with pytest.raises(RuntimeError):
        m.require_idle({"reason":"limit"})

def test_drain_summary():
    assert m.drain_summary([{"iterations":2,"reason":"idle"}])["iterations"]==2

def test_drain_queue_set():
    assert m.drain_queue_set({"a":Queue(2),"b":Queue(2)},max_iterations=1,clock=lambda:0)["unvisited"]==("b",)

def test_drain_rate():
    assert m.drain_rate({"iterations":6,"elapsed_seconds":2})==3

import pytest
from pyweb.scout_import import wait_task

class Engine:
    def __init__(self,state="processing"):
        self.state=state
        self.calls=[]
    def task(self,uid):
        self.calls.append(uid)
        return self.state

def test_frozen_clock_cannot_create_unbounded_polling():
    e=Engine()
    with pytest.raises(TimeoutError):
        wait_task(e,1,timeout=.1,interval=.05,clock=lambda:0,sleep=lambda _:None)
    assert 1<=len(e.calls)<=4

def test_invalid_id_or_clock_rejected_before_provider():
    e=Engine()
    for uid in (True,-1,2**63):
        with pytest.raises(ValueError):wait_task(e,uid)
    with pytest.raises(ValueError):wait_task(e,1,clock=lambda:float("nan"))
    assert e.calls==[]

def test_successful_task_returns_without_sleep():
    e=Engine("succeeded")
    assert wait_task(e,1,clock=lambda:0,sleep=lambda _:pytest.fail("unexpected sleep")) is None
    assert e.calls==[1]

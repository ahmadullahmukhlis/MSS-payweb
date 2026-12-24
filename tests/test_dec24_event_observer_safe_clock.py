import asyncio
from concurrent.futures import ThreadPoolExecutor
import pytest
from pyweb.events_listener_outcome_observer import OutcomeRecorder,observed_callback,observed_async_callback

@pytest.mark.parametrize("ticks",[[2,1],[float("nan"),1],[0,float("inf")]])
def test_invalid_clock_does_not_block_work(ticks):
    values=iter(ticks)
    seen=[]
    callback=observed_callback("event",lambda v:v+1,seen.append,clock=lambda:next(values))
    assert callback(1)==2
    assert seen==[]

def test_clock_failure_does_not_mask_listener_failure():
    def clock():
        raise RuntimeError("clock")
    def fail(value):
        raise ValueError("listener")
    with pytest.raises(ValueError,match="listener"):
        observed_callback("event",fail,lambda _:None,clock=clock)(1)

def test_async_clock_failure_isolated():
    async def listener(value):
        return value
    def clock():
        raise RuntimeError("clock")
    assert asyncio.run(observed_async_callback("event",listener,lambda _:None,clock=clock)(3))==3

def test_success_and_failure_recorded():
    ticks=iter([1,2,3,4])
    seen=[]
    def listener(value):
        if value is None:
            raise ValueError()
        return value
    callback=observed_callback("event",listener,seen.append,clock=lambda:next(ticks))
    assert callback(1)==1
    with pytest.raises(ValueError):
        callback(None)
    assert [v["outcome"] for v in seen]==["completed","failed"]

def test_recorder_concurrent_drain_accounting():
    recorder=OutcomeRecorder(10)
    def produce():
        for _ in range(100):
            recorder({"event":"e","outcome":"completed","seconds":1,"secret":"omit"})
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs=[pool.submit(produce) for _ in range(4)]
        first=recorder.drain()
        for job in jobs:
            job.result()
    last=recorder.drain()
    assert sum(len(r["rows"])+r["dropped"] for r in (first,last))==400
    assert all("secret" not in row for r in (first,last) for row in r["rows"])

def test_snapshot_copies():
    recorder=OutcomeRecorder()
    recorder({"event":"e","outcome":"completed","seconds":1})
    snapshot=recorder.snapshot()
    snapshot[0]["event"]="changed"
    assert recorder.snapshot()[0]["event"]=="e"

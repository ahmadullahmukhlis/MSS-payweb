import asyncio
from concurrent.futures import ThreadPoolExecutor
import pytest
from pyweb.http_request_timing_middleware import TimingRecorder, recorder_snapshot, recorder_drain, RequestTiming

def row(i):
    return {"method":"GET","route":"/items","status":200,"completed":True,"elapsed_ms":i}

def test_snapshot_and_projection():
    recorder=TimingRecorder()
    value={**row(1),"secret":"not collected"}
    recorder(value)
    value["route"]="/changed"
    snapshot=recorder_snapshot(recorder)
    assert snapshot==(row(1),)
    snapshot[0]["route"]="/changed"
    assert recorder.snapshot()==(row(1),)

def test_capacity_and_atomic_drain():
    recorder=TimingRecorder(2)
    for i in range(3):
        recorder(row(i))
    assert recorder.report()["dropped"]==1
    assert recorder_drain(recorder)=={"rows":(row(1),row(2)),"dropped":1}
    assert recorder.report()["count"]==0
    assert recorder.report()["dropped"]==0

def test_concurrent_admission_and_drain_counts():
    recorder=TimingRecorder(100)
    def produce(start):
        for i in range(start,start+100):
            recorder(row(i))
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs=[pool.submit(produce,n*100) for n in range(4)]
        first=recorder.drain()
        for job in jobs:
            job.result()
    last=recorder.drain()
    assert sum(len(r["rows"])+r["dropped"] for r in (first,last))==400

@pytest.mark.parametrize("key,value",[("method","x"*33),("route","x"*513)])
def test_label_budget(key,value):
    recorder=TimingRecorder()
    with pytest.raises(ValueError):
        recorder({**row(1),key:value})
    assert recorder.snapshot()==()

def test_async_observer_rejected():
    async def callback(value):
        pass
    async def app(scope,receive,send):
        pass
    with pytest.raises(TypeError):
        RequestTiming(app,observe=callback)

def test_observer_error_does_not_mask_app_failure():
    async def app(scope,receive,send):
        raise RuntimeError("app failure")
    def observe(value):
        raise ValueError("metrics failure")
    with pytest.raises(RuntimeError,match="app failure"):
        asyncio.run(RequestTiming(app,observe=observe)({"type":"http"},None,None))

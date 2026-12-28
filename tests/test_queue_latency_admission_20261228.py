import asyncio
import pytest
from pyweb import queue_handler_latency_metrics as m

def test_sync_async_misuse_rejected():
    async def handler(p):return p
    with pytest.raises(TypeError):m.instrument(handler,lambda _:None,name="job")

def test_dynamic_awaitable_is_failure():
    async def job():return 1
    rows=[]
    wrapped=m.instrument(lambda _:job(),rows.append,name="job",clock=lambda:1)
    with pytest.raises(TypeError):wrapped(None)
    assert rows[0]["outcome"]=="failed"

def test_wrapper_preserves_handler_metadata():
    def my_handler(p):return p
    assert m.instrument(my_handler,lambda _:None,name="job").__name__=="my_handler"

def test_name_validation_is_consistent():
    for name in (" ","a\n","a"*201):
        with pytest.raises(ValueError):m.instrument_async(lambda p:p,lambda _:None,name=name)
        with pytest.raises(ValueError):m.validate_samples([{"handler":name,"outcome":"completed","seconds":1}])

def test_sample_snapshot_and_threshold():
    rows=[{"handler":"a","outcome":"completed","seconds":1},{"handler":"a","outcome":"completed","seconds":2},{"handler":"b","outcome":"failed","seconds":0}]
    snapshot=m.validate_samples(rows)
    rows[0]["seconds"]=99
    assert snapshot[0]["seconds"]==1
    assert m.latency_threshold_report(snapshot,1)=={"total":3,"on_time":1,"late":1,"failed":1}
    assert tuple(m.per_handler_report(snapshot))==("a","b")

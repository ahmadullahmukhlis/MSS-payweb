import asyncio
import pytest
from pyweb import queue_handler_middleware_pipeline as m

def test_extend_preserves_sync_and_async_safeguards():
    p=m.extend_pipeline(m.JobPipeline(str).owned(),lambda v,n:n(v))
    assert p.thread_bound and p.single_use
    p=m.extend_pipeline(m.AsyncJobPipeline(str).owned(),m.async_transform_middleware(int))
    assert p.task_bound and asyncio.run(p.execute("1"))=="1"

def test_sync_pipeline_preflights_async_middleware():
    async def step(value,proceed):return value
    with pytest.raises(TypeError):m.JobPipeline(lambda v:v,[step])

def test_payload_inventory_validation():
    for rows in ("ab",{"x":1},None):
        with pytest.raises(ValueError):m.JobPipeline(str).run_many(rows)
        with pytest.raises(ValueError):asyncio.run(m.AsyncJobPipeline(str).batch(rows))
        with pytest.raises(ValueError):asyncio.run(m.async_pipeline_outcomes(str,rows))

def test_timeout_cannot_be_suppressed_by_handler():
    async def handler(value):
        try:await asyncio.sleep(10)
        except asyncio.CancelledError:return "late"
    with pytest.raises(TimeoutError):asyncio.run(m.AsyncJobPipeline(handler).timeout(1,.001))
    with pytest.raises(TimeoutError):asyncio.run(m.AsyncJobPipeline(handler,[m.async_timeout_middleware(.001)]).execute(1))

def test_observation_failure_does_not_replace_original_failure():
    async def handler(value):raise LookupError("original")
    async def observe(event):
        if event=="failed":raise RuntimeError("observer")
    with pytest.raises(LookupError,match="original"):
        asyncio.run(m.AsyncJobPipeline(handler,[m.async_observe_middleware(observe)]).execute(1))

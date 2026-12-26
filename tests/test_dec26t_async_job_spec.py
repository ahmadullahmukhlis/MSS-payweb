import asyncio
import pytest
from pydantic import BaseModel,ValidationError
from pyweb.async_pipeline import AsyncPipeline
from pyweb.queue import Queue
from pyweb.queue_async_job_spec import AsyncJobSpec,register_async_jobs

class Payload(BaseModel):
    count:int

async def plain(value):return value.count if isinstance(value,Payload) else value

def test_typed_registration():
    q=Queue(None);register_async_jobs(q,{"job":AsyncJobSpec(plain,schema=Payload)})
    assert q.handlers["job"]({"count":2})==2

def test_invalid_payload_precedes_middleware():
    q=Queue(None)
    async def middleware(v,n):pytest.fail("Unexpected middleware")
    register_async_jobs(q,{"job":AsyncJobSpec(plain,schema=Payload,pipeline=AsyncPipeline((middleware,)))})
    with pytest.raises(ValidationError):q.handlers["job"]({"count":"2"})

def test_transformed_payload_validation():
    q=Queue(None)
    p=AsyncPipeline().transform(lambda v:{"count":"2"})
    register_async_jobs(q,{"job":AsyncJobSpec(plain,schema=Payload,pipeline=p)})
    with pytest.raises(ValidationError):q.handlers["job"]({"count":1})

def test_pipeline_result():
    q=Queue(None)
    p=AsyncPipeline().transform(lambda v:{"count":v["count"]+1}).transform_result(lambda v:v*2)
    register_async_jobs(q,{"job":AsyncJobSpec(plain,schema=Payload,pipeline=p)})
    assert q.handlers["job"]({"count":2})==6

def test_authorization():
    q=Queue(None)
    async def deny(value,ctx):return False
    register_async_jobs(q,{"job":AsyncJobSpec(plain,authorize=deny)})
    with pytest.raises(PermissionError):q.handlers["job"]({})

def test_foreign_continuation():
    q=Queue(None)
    async def step(v,n):return await asyncio.create_task(n(v))
    register_async_jobs(q,{"job":AsyncJobSpec(plain,pipeline=AsyncPipeline((step,)))})
    with pytest.raises(RuntimeError):q.handlers["job"](1)

def test_expired_continuation():
    q=Queue(None);saved=[]
    async def step(v,n):saved.append(n);return 1
    register_async_jobs(q,{"job":AsyncJobSpec(plain,pipeline=AsyncPipeline((step,)))})
    assert q.handlers["job"](1)==1
    with pytest.raises(RuntimeError):asyncio.run(saved[0](1))

def test_leased_registration():
    q=Queue(None,lease_seconds=20)
    async def handler(v,ctx):return ctx.job_id
    register_async_jobs(q,{"job":AsyncJobSpec(handler,heartbeat=1)})
    assert q.handler_catalog()["job"]=={"with_context":True}
    class Context:
        job_id=7
        def heartbeat(self):return True
    assert q.handlers["job"]({},Context())==7

def test_registration_preflight():
    q=Queue(None,lease_seconds=20)
    with pytest.raises(ValueError):
        register_async_jobs(q,{"a":AsyncJobSpec(plain),"b":AsyncJobSpec(plain,heartbeat=15)})
    assert not q.handlers

def test_replace_explicit():
    q=Queue(None);q.register("job",lambda v:0)
    with pytest.raises(ValueError):register_async_jobs(q,{"job":AsyncJobSpec(plain)})
    register_async_jobs(q,{"job":AsyncJobSpec(plain)},replace=True)
    assert q.handlers["job"](3)==3

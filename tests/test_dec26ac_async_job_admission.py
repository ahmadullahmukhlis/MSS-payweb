import pytest
from pydantic import BaseModel
from pyweb.async_pipeline import AsyncPipeline
from pyweb.queue import Queue
from pyweb.queue_async_job_spec import AsyncJobSpec,register_async_jobs

class Payload(BaseModel):
    count:int

async def handler(value):return value.count if isinstance(value,Payload) else value

def invoke(spec,value):
    q=Queue(None);register_async_jobs(q,{"job":spec})
    return q.handlers["job"](value)

def test_admission_before_middleware():
    async def middleware(v,n):pytest.fail("Unauthorized middleware")
    spec=AsyncJobSpec(handler,pipeline=AsyncPipeline((middleware,)),admit=lambda *a:False)
    with pytest.raises(PermissionError):invoke(spec,{"count":1})

def test_admission_is_typed():
    async def admit(v,ctx):return isinstance(v,Payload) and v.count==1 and ctx is None
    assert invoke(AsyncJobSpec(handler,schema=Payload,admit=admit),{"count":1})==1

def test_admission_snapshot():
    def admit(v,ctx):v.count=10;return True
    assert invoke(AsyncJobSpec(handler,schema=Payload,admit=admit),{"count":1})==1

def test_terminal_policy_after_transform():
    p=AsyncPipeline().transform(lambda v:{"count":10})
    spec=AsyncJobSpec(handler,schema=Payload,pipeline=p,admit=lambda *a:True,authorize=lambda v,c:v.count<2)
    with pytest.raises(PermissionError):invoke(spec,{"count":1})

def test_completion_required():
    async def skip(v,n):return "skipped"
    with pytest.raises(RuntimeError):invoke(AsyncJobSpec(handler,pipeline=AsyncPipeline((skip,)),require_completion=True),1)
    assert invoke(AsyncJobSpec(handler,pipeline=AsyncPipeline((skip,))),1)=="skipped"

def test_recovered_handler_failure():
    async def fail(v):raise ValueError("private")
    p=AsyncPipeline().recover((ValueError,),lambda e:"recovered")
    with pytest.raises(RuntimeError):invoke(AsyncJobSpec(fail,pipeline=p,require_completion=True),1)

def test_completed_result_transformed():
    p=AsyncPipeline().transform_result(lambda v:v*2)
    assert invoke(AsyncJobSpec(handler,pipeline=p,require_completion=True),2)==4

def test_payload_budget_before_middleware():
    async def step(v,n):pytest.fail("Unexpected middleware")
    with pytest.raises(ValueError):invoke(AsyncJobSpec(handler,pipeline=AsyncPipeline((step,)),max_payload_bytes=10),{"x":"a"*100})

def test_transformed_budget():
    p=AsyncPipeline().transform(lambda v:{"x":"a"*100})
    with pytest.raises(ValueError):invoke(AsyncJobSpec(handler,pipeline=p,max_payload_bytes=10),1)

def test_invalid_options():
    with pytest.raises(ValueError):AsyncJobSpec(handler,require_completion=1)
    with pytest.raises(ValueError):AsyncJobSpec(handler,max_payload_bytes=True)
    with pytest.raises(TypeError):AsyncJobSpec(handler,admit="bad")

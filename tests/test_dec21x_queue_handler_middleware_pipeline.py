import asyncio,pytest
from pyweb.queue_handler_middleware_pipeline import *
def test_execute():assert asyncio.run(AsyncJobPipeline(lambda v:v+1).execute(1))==2
def test_append():assert len(AsyncJobPipeline(str).append(async_transform_middleware(int)).middleware)==1
def test_prepend():assert len(AsyncJobPipeline(str).prepend(async_transform_middleware(int)).middleware)==1
def test_timeout():
    async def slow(v):await asyncio.sleep(1)
    with pytest.raises(TimeoutError):asyncio.run(AsyncJobPipeline(slow).timeout(1,.001))
def test_batch():assert asyncio.run(AsyncJobPipeline(lambda v:v*2).batch([1,2]))==(2,4)
def test_auth():
    with pytest.raises(PermissionError):asyncio.run(AsyncJobPipeline(str,[async_authorize_middleware(lambda _:False)]).execute(1))
def test_transform():assert asyncio.run(AsyncJobPipeline(str,[async_transform_middleware(lambda v:v+1)]).execute(1))=="2"
def test_result():assert asyncio.run(AsyncJobPipeline(int,[async_result_middleware(str)]).execute("1"))=="1"
def test_observe():
    events=[];asyncio.run(AsyncJobPipeline(str,[async_observe_middleware(events.append)]).execute(1));assert events==["start","completed"]
def test_guarded():assert asyncio.run(async_guarded_pipeline(str,lambda _:True).execute(1))=="1"

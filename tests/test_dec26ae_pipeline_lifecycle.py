import asyncio
import pytest
from pyweb.async_pipeline import AsyncPipeline

def test_expired_continuation():
    async def main():
        saved=[]
        async def step(value,next):saved.append(next);return value
        p=AsyncPipeline((step,))
        assert await p.run(1,lambda x:pytest.fail("Unexpected destination"))==1
        with pytest.raises(RuntimeError,match="expired"):await saved[0](2)
    asyncio.run(main())

def test_cross_task_denied():
    async def main():
        async def step(value,next):
            with pytest.raises(RuntimeError,match="another task"):
                await asyncio.create_task(next(value))
            return await next(value+1)
        assert await AsyncPipeline((step,)).then_return(1)==2
    asyncio.run(main())

def test_expired_after_exception():
    async def main():
        saved=[]
        async def step(value,next):saved.append(next);raise ValueError()
        with pytest.raises(ValueError):await AsyncPipeline((step,)).then_return(1)
        with pytest.raises(RuntimeError,match="expired"):await saved[0](1)
    asyncio.run(main())

def test_nested_branch_same_task():
    p=AsyncPipeline().branch(lambda x:True,AsyncPipeline().transform(lambda x:x+1),AsyncPipeline())
    assert asyncio.run(p.then_return(1))==2

def test_required():
    async def main():
        with pytest.raises(RuntimeError):
            await AsyncPipeline().stop_if(lambda x:True,lambda x:0).run_required(1,lambda x:x)
        assert await AsyncPipeline().transform_result(lambda x:x+1).run_required(1,lambda x:x)==2
    asyncio.run(main())

def test_recovered_destination():
    async def fail(x):raise ValueError()
    with pytest.raises(RuntimeError):
        asyncio.run(AsyncPipeline().recover((ValueError,),lambda e:0).run_required(1,fail))

def test_swallowed_timeout():
    async def work(value):
        try:await asyncio.sleep(10)
        except asyncio.CancelledError:return value
    with pytest.raises(TimeoutError):asyncio.run(AsyncPipeline().timeout(.01).run(1,work))
    with pytest.raises(TimeoutError):asyncio.run(AsyncPipeline().run_deadline(1,work,seconds=.01))

def test_authorized_preflight():
    async def main():
        p=AsyncPipeline().tap(lambda x:pytest.fail("Denied middleware"))
        with pytest.raises(PermissionError):await p.run_authorized(1,lambda x:x,actor="a",authorize=lambda a,v:False)
    asyncio.run(main())

def test_finally_result():
    seen=[]
    p=AsyncPipeline().finally_result(lambda ok,v:seen.append((ok,v)))
    assert asyncio.run(p.then_return(3))==3
    def fail(x):raise ValueError("private")
    with pytest.raises(ValueError):asyncio.run(p.run(3,fail))
    assert seen[0]==(True,3) and seen[1][0] is False and isinstance(seen[1][1],ValueError)

def test_settled_concurrent():
    async def main():
        async def work(x):
            if x==2:raise ValueError("private")
            return x*2
        rows=await AsyncPipeline().run_concurrent_settled([1,2,3],work,concurrency=2)
        assert rows==({"ok":True,"value":2,"error_type":None},{"ok":False,"value":None,"error_type":"ValueError"},{"ok":True,"value":6,"error_type":None})
    asyncio.run(main())

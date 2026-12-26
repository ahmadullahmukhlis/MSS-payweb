import asyncio
import time
import pytest
from pyweb.async_pipeline import AsyncPipeline

def run(c):return asyncio.run(c)

async def swallow():
    try:await asyncio.sleep(10)
    except asyncio.CancelledError:pass

def test_late_continuation():
    async def step(v,next):
        await swallow()
        return await next(v)
    with pytest.raises(TimeoutError):
        run(AsyncPipeline((step,)).run_deadline(1,lambda v:pytest.fail("late destination"),seconds=.01))

def test_cpu_deadline():
    async def step(v,next):
        time.sleep(.03)
        return await next(v)
    with pytest.raises(TimeoutError):
        run(AsyncPipeline((step,)).run_deadline(1,lambda v:pytest.fail("late destination"),seconds=.01))

def test_nested_deadline():
    async def step(v,next):
        await swallow()
        return await AsyncPipeline().run(v,lambda v:pytest.fail("late nested destination"))
    with pytest.raises(TimeoutError):run(AsyncPipeline((step,)).run_deadline(1,lambda v:v,seconds=.01))

def test_timeout_middleware():
    async def step(v,next):
        await swallow()
        return await next(v)
    with pytest.raises(TimeoutError):run(AsyncPipeline().timeout(.01).append(step).run(1,lambda v:pytest.fail("late destination")))

def test_required_deadline():
    async def stop(v,next):return v
    with pytest.raises(RuntimeError):run(AsyncPipeline((stop,)).run_required_deadline(1,lambda v:v))

def test_policy_timeout():
    async def allow(*a):await swallow();return True
    with pytest.raises(TimeoutError):
        run(AsyncPipeline().run_authorized_deadline(1,lambda v:pytest.fail("late destination"),actor="u",authorize=allow,seconds=.01))

def test_authorized_snapshot():
    def allow(a,v):v.append(2);return True
    original=[1]
    assert run(AsyncPipeline().run_authorized_deadline(original,lambda v:v,actor="u",authorize=allow))==[1]
    assert original==[1]

def test_batch_preflight():
    with pytest.raises(PermissionError):
        run(AsyncPipeline().run_reviewed_batch({"a":1,"b":2},lambda v:pytest.fail("premature destination"),actor="u",authorize=lambda a,k,v:k=="a"))

def test_batch_order_and_settled():
    async def dest(v):
        if v==2:raise ValueError("private")
        return v*2
    result=run(AsyncPipeline().run_reviewed_batch({"b":2,"a":1},dest,actor="u",authorize=lambda *a:True,settled=True))
    assert tuple(result)==("b","a")
    assert result["b"]=={"ok":False,"value":None,"error_type":"ValueError"}
    assert result["a"]["value"]==2

def test_deadline_scope_restored():
    async def main():
        with pytest.raises(TimeoutError):await AsyncPipeline().run_deadline(1,lambda v:swallow(),seconds=.01)
        assert await AsyncPipeline().run(2,lambda v:v)==2
    run(main())

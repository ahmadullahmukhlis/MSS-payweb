import asyncio
import pytest
from pyweb.event_async_dispatch_policy import dispatch_graph_deadline

async def ok(payload):return payload

def run(listeners,dependencies=None,**options):
    return asyncio.run(dispatch_graph_deadline(listeners,{"value":1},dependencies or {},**options))

def test_ordered_results():
    result=run({"b":ok,"a":ok},{"b":["a"]})
    assert list(result)==["b","a"]
    assert all(row["status"]=="ok" for row in result.values())

def test_payload_isolation():
    async def mutate(p):
        p["value"]=2
        return p
    result=run({"a":mutate,"b":ok})
    assert result["b"]["value"]=={"value":1}

def test_dependency_failure_propagates():
    async def fail(p):raise RuntimeError("private")
    result=run({"a":fail,"b":ok,"c":ok},{"b":["a"],"c":["b"]})
    assert result["a"]=={"status":"failed","error_type":"RuntimeError"}
    assert result["b"]==result["c"]=={"status":"skipped","reason":"dependency"}

def test_no_layer_barrier():
    async def scenario():
        release=asyncio.Event()
        async def slow(p):
            await release.wait()
        async def child(p):
            release.set()
        result=await dispatch_graph_deadline({"slow":slow,"fast":ok,"child":child},None,
                 {"child":["fast"]},concurrency=2,seconds=1)
        assert all(r["status"]=="ok" for r in result.values())
    asyncio.run(scenario())

def test_concurrency_limit():
    async def scenario():
        active=peak=0
        async def listener(p):
            nonlocal active,peak
            active+=1;peak=max(peak,active)
            await asyncio.sleep(.001)
            active-=1
        await dispatch_graph_deadline({str(i):listener for i in range(10)},None,{},concurrency=2)
        assert peak==2
    asyncio.run(scenario())

def test_deadline_distinguishes_never_started():
    async def slow(p):await asyncio.sleep(10)
    result=run({"a":slow,"b":ok},concurrency=1,seconds=.01)
    assert result["a"]=={"status":"unknown","reason":"deadline"}
    assert result["b"]=={"status":"not_started","reason":"deadline"}

def test_per_listener_deadline():
    async def slow(p):await asyncio.sleep(10)
    result=run({"a":slow,"b":ok,"c":ok},{"b":["a"]},listener_seconds={"a":.01},seconds=1)
    assert result["a"]["status"]=="unknown"
    assert result["b"]["status"]=="skipped" and result["c"]["status"]=="ok"

def test_application_timeout_is_failure():
    async def fail(p):raise TimeoutError("private")
    assert run({"a":fail})["a"]=={"status":"failed","error_type":"TimeoutError"}

def test_cancel_cleans_running_listeners():
    async def scenario():
        entered=asyncio.Event();ended=asyncio.Event()
        async def listener(p):
            entered.set()
            try:await asyncio.Event().wait()
            finally:ended.set()
        task=asyncio.create_task(dispatch_graph_deadline({"a":listener},None,{}))
        await entered.wait();task.cancel()
        with pytest.raises(asyncio.CancelledError):await task
        assert ended.is_set()
    asyncio.run(scenario())

def test_preflight_validation():
    with pytest.raises(ValueError):run({"a":ok,"b":ok},{"a":["b"],"b":["a"]})
    with pytest.raises(ValueError):run({"a":ok},listener_seconds={"b":1})
    with pytest.raises(ValueError):run({"a":ok},concurrency=True)

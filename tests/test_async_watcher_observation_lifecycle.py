import asyncio
import inspect
from types import SimpleNamespace
import pytest
from pyweb.watcher_hooks import Buffer, CURRENT, observed

@pytest.mark.parametrize("status", [200, 404])
def test_async_http_observation(status):
    @observed("http", "request", http=True)
    async def request():
        await asyncio.sleep(0)
        return SimpleNamespace(status_code=status)
    assert inspect.iscoroutinefunction(request)
    buffer = Buffer(None, "test", 10, 100)
    token = CURRENT.set(buffer)
    try:
        assert asyncio.run(request()).status_code == status
    finally:
        CURRENT.reset(token)
    assert len(buffer.events) == 1
    assert buffer.events[0]["status"] == status
    assert buffer.events[0]["outcome"] == ("ok" if status < 400 else "error")

def test_async_failure_is_observed():
    @observed("cache", "get")
    async def fail():
        raise RuntimeError("failure")
    buffer = Buffer(None, "test", 10, 100)
    token = CURRENT.set(buffer)
    try:
        with pytest.raises(RuntimeError):
            asyncio.run(fail())
    finally:
        CURRENT.reset(token)
    assert buffer.events[0]["outcome"] == "error"

def test_async_observation_is_inert_without_capture():
    @observed("http", "request", http=True)
    async def request():
        return 42
    assert asyncio.run(request()) == 42

def test_async_redis_dual_observation():
    @observed("cache", "get", also_redis=True)
    async def get():
        return "value"
    buffer = Buffer(None, "test", 10, 100)
    token = CURRENT.set(buffer)
    try:
        assert asyncio.run(get()) == "value"
    finally:
        CURRENT.reset(token)
    assert [event["kind"] for event in buffer.events] == ["cache", "redis"]

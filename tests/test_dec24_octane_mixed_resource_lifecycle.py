import asyncio
from contextlib import contextmanager,asynccontextmanager
import pytest
from pyweb.octane_resources import ResourceMiddleware,resource,resource_scope_active,resource_many

def test_mixed_factories_and_reverse_cleanup():
    async def run():
        seen=[]
        @contextmanager
        def first():
            seen.append("open-a")
            try:yield "a"
            finally:seen.append("close-a")
        @asynccontextmanager
        async def second():
            seen.append("open-b")
            try:yield "b"
            finally:seen.append("close-b")
        async def factory():return second()
        async def app(*args):
            assert resource_many(["a","b"])=={"a":"a","b":"b"}
            assert resource_scope_active()
        await ResourceMiddleware(app,factories={"a":first,"b":factory})({"type":"http"},None,None)
        assert seen==["open-a","open-b","close-b","close-a"]
        assert not resource_scope_active()
    asyncio.run(run())

def test_partial_startup_failure_cleans_up():
    async def run():
        closed=[]
        @contextmanager
        def first():
            try:yield 1
            finally:closed.append(True)
        async def app(*args):pytest.fail("app called")
        with pytest.raises(TypeError):
            await ResourceMiddleware(app,factories={"a":first,"b":lambda:object()})({"type":"http"},None,None)
        assert closed==[True]
        assert not resource_scope_active()
    asyncio.run(run())

def test_nested_scope_hidden_during_acquisition_and_cleanup():
    async def run():
        @contextmanager
        def outer():yield "outer"
        @contextmanager
        def inner():
            assert not resource_scope_active()
            try:yield "inner"
            finally:assert not resource_scope_active()
        async def inside(*args):assert resource("x")=="inner"
        async def outside(*args):
            await ResourceMiddleware(inside,factories={"x":inner})({"type":"http"},None,None)
            assert resource("x")=="outer"
            with pytest.raises(ValueError):resource_many([[]])
        await ResourceMiddleware(outside,factories={"x":outer})({"type":"http"},None,None)
    asyncio.run(run())

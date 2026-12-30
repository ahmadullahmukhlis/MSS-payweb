import asyncio
import pytest
from pyweb.container import Container


def test_async_scope_rejects_unfinished_results_and_exits():
    async def run():
        container=Container()
        async def value():return 7
        coroutine=value()
        async def nested():return coroutine
        def generator():yield 7
        async def async_generator():yield 7
        for callback in (nested,generator,async_generator):
            with pytest.raises(TypeError,match="Expected completed async callback"):
                await container.call_async_in_scope(callback)
            assert not container.in_scope()
        assert coroutine.cr_frame is None
        assert await container.call_async(value)==7
        assert await container.call_async(lambda:8)==8
    asyncio.run(run())

import asyncio
import pytest
from sqlalchemy import select,literal
from pyweb.database_async_session import async_authorized_rows


def test_authorization_fails_closed_and_disposes_lazy_decisions():
    async def run():
        async def decide():
            return True
        async def async_values():
            yield True
        def values():
            yield True
        coroutine=decide()
        generator=values()
        async_generator=async_values()
        async def nested(actor):
            return coroutine
        for authorize in (nested,lambda actor:generator,lambda actor:async_generator,lambda actor:1):
            with pytest.raises(PermissionError,match="Query denied"):
                await async_authorized_rows(object(),select(literal(1)),actor=object(),authorize=authorize)
        assert coroutine.cr_frame is None
        assert generator.gi_frame is None
        assert async_generator.ag_frame is None
        assert await async_authorized_rows(object(),select(literal(1)).limit(0),actor=object(),authorize=lambda actor:True)==[]
    asyncio.run(run())

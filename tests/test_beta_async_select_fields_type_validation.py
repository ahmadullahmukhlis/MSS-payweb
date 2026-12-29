import asyncio
import pytest
from pyweb.orm_async_query import AsyncQuery


def test_invalid_projection_rejected_without_session_or_query_access():
    async def run():
        for names in ((), ([],), ({},), (None,), (1,), ("id","id"), ("id",)*65):
            with pytest.raises(ValueError, match="Invalid projection"):
                await AsyncQuery.select_fields(object(), *names)
    asyncio.run(run())

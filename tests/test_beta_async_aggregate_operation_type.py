import asyncio
import pytest
from pyweb.orm_async_query import AsyncQuery


def test_invalid_aggregate_operations_are_rejected_before_session_access():
    async def run():
        for operation in ([], {}, None, 1, "unknown"):
            with pytest.raises(ValueError, match="Invalid aggregate"):
                await AsyncQuery.aggregate(object(), "id", operation)
            with pytest.raises(ValueError, match="Invalid aggregate"):
                await AsyncQuery.aggregate_many(object(), {"metric": ("id", operation)})
    asyncio.run(run())

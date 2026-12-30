import asyncio
import pytest
from sqlalchemy import select,literal
from pyweb.orm_async_query import AsyncQuery


def test_async_all_empty_selection_does_not_access_session():
    async def run():
        class Query:
            _cap=staticmethod(AsyncQuery._cap)
            def _scoped(self):
                return select(literal(1)).limit(0)
        assert await AsyncQuery.all(Query())==[]
        for maximum in (0,True,10001):
            with pytest.raises(ValueError,match="Invalid row budget"):
                await AsyncQuery.all(Query(),maximum=maximum)
    asyncio.run(run())

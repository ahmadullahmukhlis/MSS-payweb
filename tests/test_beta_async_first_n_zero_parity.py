import asyncio
import pytest
from sqlalchemy import select, literal
from pyweb.orm_async_query import AsyncQuery


def test_async_first_n_zero_and_invalid_counts_do_not_access_query():
    async def run():
        assert await AsyncQuery.first_n(object(), 0) == []
        for count in (-1, True, 10001, "2"):
            with pytest.raises(ValueError, match="Invalid row count"):
                await AsyncQuery.first_n(object(), count)
    asyncio.run(run())


def test_async_first_n_preserves_smaller_existing_limit():
    async def run():
        class Query:
            statement = select(literal(1)).limit(1)
            _cap = staticmethod(AsyncQuery._cap)
            def _new(self, statement):
                self.statement = statement
                return self
            async def all(self, *, maximum):
                assert maximum == 3
                assert self.statement._limit_clause.value == 1
                return [1]
        assert await AsyncQuery.first_n(Query(), 3) == [1]
    asyncio.run(run())

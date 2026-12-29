import asyncio
import pytest
from sqlalchemy import select, literal
from pyweb.orm_async_query import AsyncQuery


def test_async_first_skips_empty_window_and_closes_result():
    async def run():
        class Result:
            closed = False
            broken = False
            def first(self):
                if self.broken:
                    raise RuntimeError("read failed")
                return 7
            def close(self):
                self.closed = True
        class Session:
            calls = 0
            result = Result()
            async def scalars(self, statement):
                self.calls += 1
                return self.result
        class Query:
            session = Session()
            statement = select(literal(7)).limit(0)
            _first_cap = staticmethod(AsyncQuery._first_cap)
            def _scoped(self):
                return self.statement
        query = Query()
        assert await AsyncQuery.first(query) is None
        assert query.session.calls == 0
        query.statement = select(literal(7))
        assert await AsyncQuery.first(query) == 7
        assert query.session.result.closed
        query.session.result.closed = False
        query.session.result.broken = True
        with pytest.raises(RuntimeError, match="read failed"):
            await AsyncQuery.first(query)
        assert query.session.result.closed
    asyncio.run(run())

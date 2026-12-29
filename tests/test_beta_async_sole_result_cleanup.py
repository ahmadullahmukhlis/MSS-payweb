import asyncio
import pytest
from sqlalchemy import select, literal
from pyweb.orm_async_query import AsyncQuery


def test_sole_closes_results_and_skips_empty_window():
    async def run():
        class Result:
            closed = False
            rows = []
            def unique(self):
                return self
            def all(self):
                return self.rows
            def close(self):
                self.closed = True
        class Session:
            calls = 0
            result = Result()
            async def scalars(self, stmt):
                self.calls += 1
                return self.result
        class Query:
            session = Session()
            _cap = staticmethod(AsyncQuery._cap)
            statement = select(literal(1)).limit(0)
            def _scoped(self):
                return self.statement
        query = Query()
        with pytest.raises(ValueError, match="Expected exactly one model"):
            await AsyncQuery.sole(query)
        assert query.session.calls == 0
        query.statement = select(literal(1))
        for rows in ([], [1,2], [1]):
            query.session.result.rows = rows
            query.session.result.closed = False
            if len(rows) == 1:
                assert await AsyncQuery.sole(query) == 1
            else:
                with pytest.raises(ValueError, match="Expected exactly one model"):
                    await AsyncQuery.sole(query)
            assert query.session.result.closed
    asyncio.run(run())

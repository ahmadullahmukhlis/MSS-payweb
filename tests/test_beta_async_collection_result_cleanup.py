import asyncio
import pytest
from sqlalchemy import select, literal
from pyweb.orm_async_query import AsyncQuery


@pytest.mark.parametrize("broken", [False, True])
def test_async_collection_closes_result(broken):
    async def run():
        class Result:
            closed = False
            def unique(self):
                return self
            def all(self):
                if broken:
                    raise RuntimeError("read failed")
                return [1]
            def close(self):
                self.closed = True
        result = Result()
        class Session:
            async def scalars(self, statement):
                return result
        class Query:
            session = Session()
            _cap = staticmethod(AsyncQuery._cap)
            def _scoped(self):
                return select(literal(1))
        if broken:
            with pytest.raises(RuntimeError, match="read failed"):
                await AsyncQuery.all(Query())
        else:
            assert await AsyncQuery.all(Query()) == [1]
        assert result.closed
    asyncio.run(run())

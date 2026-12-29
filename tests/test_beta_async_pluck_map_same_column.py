import asyncio
import pytest
from pyweb.orm_async_query import AsyncQuery


def test_same_column_map_preserves_projection_and_identity_validation():
    async def run():
        class Query:
            rows=[{"id":1},{"id":2}]
            async def select_fields(self,*names,maximum):
                assert names==("id",)
                assert maximum==2
                return self.rows
        query=Query()
        assert await AsyncQuery.pluck_map(query,"id","id",maximum=2)=={1:1,2:2}
        for rows in ([{"id":1},{"id":1}],[{"id":None}]):
            query.rows=rows
            with pytest.raises(ValueError,match="Duplicate or null key"):
                await AsyncQuery.pluck_map(query,"id","id",maximum=2)
        with pytest.raises(ValueError,match="Invalid projection"):
            await AsyncQuery.pluck_map(object(),[],[])
    asyncio.run(run())

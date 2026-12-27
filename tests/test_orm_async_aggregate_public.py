import asyncio
from unittest.mock import AsyncMock
from pyweb.orm_async_query import AsyncQuery

def test_aggregate_public_api():
    async def run():
        q=object.__new__(AsyncQuery)
        q.aggregate=AsyncMock(return_value=7)
        for method,op in [('sum','sum'),('average','avg'),('minimum','min'),('maximum','max')]:
            assert await getattr(q,method)('score') == 7
            q.aggregate.assert_awaited_with('score',op)
        q.aggregate_many=AsyncMock(return_value={'result':3})
        assert await q.count_non_null('score') == 3
        q.aggregate_many.assert_awaited_with({'result':('score','count')})
        assert await q.count_distinct('score') == 3
        q.aggregate_many.assert_awaited_with({'result':('score','count_distinct')})
        q._count_null_projection=AsyncMock(return_value=2)
        assert await q.count_null('score') == 2
        q.aggregate.return_value=None
        assert await q.aggregate_or('score','sum',0) == 0
        q.aggregate_many.return_value={'minimum':1,'maximum':9}
        assert await q.column_span('score') == (1,9)
        q.exists=AsyncMock(return_value=False)
        assert await q.doesnt_exist()
    asyncio.run(run())

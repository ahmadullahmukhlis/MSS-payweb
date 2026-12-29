import asyncio
from pyweb.orm_async_query import AsyncQuery


def test_pluck_tuples_snapshots_mutable_selection():
    async def run():
        names = ["id", "name"]
        class Projection:
            async def select_fields(self, *fields, maximum):
                assert fields == ("id", "name")
                names[:] = ["other"]
                await asyncio.sleep(0)
                return [{"id": 1, "name": "Ada"}]
        assert await AsyncQuery.pluck_tuples(Projection(), names) == [(1, "Ada")]
    asyncio.run(run())

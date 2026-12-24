import asyncio
import pytest
from contextlib import aclosing
from sqlalchemy import select,literal
from sqlalchemy.ext.asyncio import create_async_engine
from pyweb import database_async_session as m

def test_query_operations():
    async def run():
        pytest.importorskip("aiosqlite")
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            factory=m.async_database_factory(engine)
            async with m.async_session_scope(factory) as s:
                stmt=select(literal(7).label("id"))
                assert await m.async_select_rows(s,stmt.limit(0))==[]
                assert await m.async_first_row(s,stmt.limit(0)) is None
                assert await m.async_first_row(s,stmt)=={"id":7}
                assert await m.async_sole_row(s,stmt)=={"id":7}
                assert await m.async_exists(s,stmt)
                assert not await m.async_exists(s,stmt.limit(0))
                assert await m.async_scalar_value(s,stmt)==7
                assert await m.async_pluck(s,stmt)==[7]
                assert await m.async_index_rows(s,stmt,"id")=={7:{"id":7}}
                assert await m.async_authorized_rows(s,stmt,actor=1,authorize=lambda a:True)==[{"id":7}]
                with pytest.raises(PermissionError):
                    await m.async_authorized_rows(s,stmt,actor=1,authorize=lambda a:False)
                with pytest.raises(ValueError):await m.async_sole_row(s,stmt.limit(0))
                with pytest.raises(ValueError):await m.async_index_rows(s,stmt,"missing")
        finally:await engine.dispose()
    asyncio.run(run())

def test_stream_closes_and_preserves_limit():
    async def run():
        class Result:
            closed=False
            async def mappings(self):
                yield {"id":1}
                yield {"id":2}
            async def close(self):self.closed=True
        class Session:
            result=Result()
            async def stream(self,stmt):
                assert stmt._limit_clause.value==1
                return self.result
        session=Session()
        async with aclosing(m.async_stream_rows(session,select(literal(1)).limit(1))) as rows:
            assert await anext(rows)=={"id":1}
        assert session.result.closed
    asyncio.run(run())

def test_transaction_batch_and_deadline_rollback():
    async def run():
        pytest.importorskip("aiosqlite")
        from sqlalchemy import text
        engine=create_async_engine("sqlite+aiosqlite://")
        factory=m.async_database_factory(engine)
        async def setup(s):await s.execute(text("CREATE TABLE items (id INTEGER)"))
        async def add(s):await s.execute(text("INSERT INTO items VALUES (1)"));return 1
        async def count(s):return (await s.execute(text("SELECT COUNT(*) FROM items"))).scalar_one()
        async def late(s):
            await add(s)
            try:await asyncio.sleep(10)
            except asyncio.CancelledError:return 1
        try:
            await m.async_run_transaction(factory,setup)
            assert await m.async_transaction_batch(factory,[add,count])==(1,1)
            with pytest.raises(TimeoutError):await m.async_transaction_timeout(factory,late,seconds=.01)
            assert await m.async_run_transaction(factory,count)==1
        finally:await engine.dispose()
    asyncio.run(run())

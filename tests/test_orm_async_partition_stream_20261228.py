import asyncio
import pytest
from sqlalchemy import create_engine,select,literal,union_all
from sqlalchemy.orm import Session
from sqlalchemy.ext.asyncio import create_async_engine,AsyncSession
from pyweb import orm_query_chunk_stream as m

def statement():return union_all(*(select(literal(i)) for i in range(5)))

def test_take_validates_even_when_zero():
    with Session(create_engine("sqlite://")) as s:
        with pytest.raises(ValueError):m.stream_take(s,statement(),0,size=0)
        assert m.stream_take(s,statement(),0)==()

def test_group_key_validation():
    with Session(create_engine("sqlite://")) as s:
        with pytest.raises(ValueError,match="Unhashable"):m.stream_group_reduce(s,statement(),lambda _:[],lambda a,b:a+b,lambda _:0)

def test_async_partition_and_collection():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with AsyncSession(engine) as s:
                parts=[p async for p in m.async_stream_partitions(s,statement(),size=2,scalars=True)]
                assert parts==[(0,1),(2,3),(4,)]
                assert await m.async_stream_bounded_collect(s,statement(),maximum=5)==(0,1,2,3,4)
                with pytest.raises(ValueError):await m.async_stream_bounded_collect(s,statement(),maximum=2)
        finally:await engine.dispose()
    asyncio.run(run())

def test_async_callback_stops_and_connection_reusable():
    pytest.importorskip("aiosqlite")
    async def run():
        engine=create_async_engine("sqlite+aiosqlite://")
        try:
            async with AsyncSession(engine) as s:
                seen=[]
                async def callback(part):seen.append(part);return False
                assert await m.async_each_partition(s,statement(),callback,size=2,scalars=True)==2
                assert seen==[(0,1)]
                assert await s.scalar(select(literal(42)))==42
        finally:await engine.dispose()
    asyncio.run(run())

def test_async_invalid_session_and_options():
    async def run():
        with pytest.raises(TypeError):await m.async_stream_bounded_collect(None,statement())
        with pytest.raises(ValueError):await m.async_stream_bounded_collect(None,statement(),size=0)
    asyncio.run(run())

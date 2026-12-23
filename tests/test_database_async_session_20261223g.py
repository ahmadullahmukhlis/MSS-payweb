import asyncio
import pytest
from unittest.mock import AsyncMock,Mock,MagicMock
from pyweb import database_async_session as m

def test_async_database_factory():
    with pytest.raises(TypeError):m.async_database_factory(None)

def test_async_transaction():
    assert hasattr(m.async_transaction(lambda:None),'__aenter__')

def test_async_session_scope():
    assert hasattr(m.async_session_scope(lambda:None),'__aenter__')

def test_async_call():
    async def f(v):return v+1
    assert asyncio.run(m.async_call(f,1))==2

def test_async_run_transaction():
    from contextlib import asynccontextmanager
    @asynccontextmanager
    async def scope():yield 's'
    class S:
        def begin(self):return scope()
    @asynccontextmanager
    async def factory():yield S()
    async def f(s):return 4
    assert asyncio.run(m.async_run_transaction(factory,f))==4

def test_async_savepoint():
    from contextlib import asynccontextmanager
    @asynccontextmanager
    async def nested():yield
    s=Mock();s.in_transaction.return_value=True;s.begin_nested.side_effect=nested;s.flush=AsyncMock()
    async def f(s):return 2
    assert asyncio.run(m.async_savepoint(s,f))==2;s.flush.assert_awaited_once()

def test_async_ping():
    with pytest.raises(TypeError):asyncio.run(m.async_ping(None))

def test_async_select_rows():
    from sqlalchemy import select,literal
    class Result:
        async def mappings(self):yield {'x':1}
        async def close(self):pass
    s=Mock();s.stream=AsyncMock(return_value=Result());assert asyncio.run(m.async_select_rows(s,select(literal(1))))==[{'x':1}]

def test_async_transaction_dependency():
    import inspect
    assert inspect.isasyncgenfunction(m.async_transaction_dependency(lambda:None))

def test_async_database_lifespan():
    with pytest.raises(TypeError):m.async_database_lifespan(None)

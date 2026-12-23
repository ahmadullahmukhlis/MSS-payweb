from contextlib import asynccontextmanager
import inspect
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine,async_sessionmaker

def async_database_factory(engine,*,expire_on_commit=False):
    if not isinstance(engine,AsyncEngine) or type(expire_on_commit) is not bool:raise TypeError('AsyncEngine required')
    return async_sessionmaker(engine,expire_on_commit=expire_on_commit)

def async_transaction(factory):
    if not callable(factory):raise TypeError('Session factory required')
    @asynccontextmanager
    async def manager():
        async with factory() as session:
            async with session.begin():yield session
    return manager()

def async_session_scope(factory):
    if not callable(factory):raise TypeError('Session factory required')
    @asynccontextmanager
    async def manager():
        async with factory() as session:yield session
    return manager()

async def async_call(callback,*args,**kwargs):
    if not callable(callback):raise TypeError('Callback required')
    value=callback(*args,**kwargs)
    if not inspect.isawaitable(value):raise TypeError('Async callback required')
    return await value

async def async_run_transaction(factory,callback):
    async with async_transaction(factory) as session:return await async_call(callback,session)

async def async_savepoint(session,callback):
    if not session.in_transaction():raise RuntimeError('Active transaction required')
    async with session.begin_nested():
        result=await async_call(callback,session);await session.flush();return result

async def async_ping(engine):
    if not isinstance(engine,AsyncEngine):raise TypeError('AsyncEngine required')
    async with engine.connect() as connection:return (await connection.execute(text('SELECT 1'))).scalar_one()==1

async def async_select_rows(session,statement,*,limit=1000):
    from sqlalchemy.sql import Select
    if not isinstance(statement,Select) or type(limit) is not int or not 1<=limit<=10000:raise ValueError('Expected bounded SELECT')
    result=await session.stream(statement.limit(limit+1));rows=[]
    try:
        async for row in result.mappings():
            if len(rows)>=limit:raise ValueError('Row budget exceeded')
            rows.append(dict(row))
    finally:await result.close()
    return rows

def async_transaction_dependency(factory):
    if not callable(factory):raise TypeError('Session factory required')
    async def dependency():
        async with async_transaction(factory) as session:yield session
    return dependency

def async_database_lifespan(engine,*,attribute='pyweb_async_sessions'):
    factory=async_database_factory(engine)
    if not isinstance(attribute,str) or not attribute.isidentifier() or attribute.startswith('_'):raise ValueError('Invalid state name')
    @asynccontextmanager
    async def lifespan(app):
        if hasattr(app.state,attribute):raise RuntimeError('Session factory already registered')
        setattr(app.state,attribute,factory)
        try:yield
        finally:
            delattr(app.state,attribute);await engine.dispose()
    return lifespan

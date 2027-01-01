from contextlib import asynccontextmanager
import inspect
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine,AsyncSession,async_sessionmaker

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
    if not inspect.isawaitable(value):
        if inspect.isasyncgen(value):await value.aclose()
        elif inspect.isgenerator(value):value.close()
        raise TypeError('Async callback required')
    result=await value
    if inspect.isawaitable(result):
        if inspect.iscoroutine(result):result.close()
        raise TypeError("Async callback returned an unfinished awaitable")
    if inspect.isasyncgen(result):
        await result.aclose()
        raise TypeError("Async callback returned a lazy async generator")
    if inspect.isgenerator(result):
        result.close()
        raise TypeError("Async callback returned a lazy generator")
    return result

async def async_run_transaction(factory,callback,*,seconds=None):
    if not callable(callback):
        raise TypeError("Callback required")
    return (await async_transaction_batch(factory,(callback,),seconds=seconds))[0]

@asynccontextmanager
async def async_savepoint_scope(session):
    """Keep SQLite SAVEPOINT release inside a real outer transaction.

    The caller owns the outer transaction. Never commit it from a callback.
    """
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    if isinstance(session,AsyncSession):
        connection=await session.connection()
        if connection.dialect.name=="sqlite":
            def ensure_outer(conn):
                if not conn.connection.driver_connection.in_transaction:
                    conn.exec_driver_sql("BEGIN")
            await connection.run_sync(ensure_outer)
    from sqlalchemy import event
    async with session.begin_nested() as savepoint:
        owned=savepoint.sync_transaction
        def prevent_commit(sync_session):
            nested=sync_session.get_nested_transaction()
            if nested is owned or nested is None:
                raise RuntimeError("Callback must not commit owned savepoint")
        event.listen(session.sync_session,"before_commit",prevent_commit)
        try:
            yield session
            if not savepoint.is_active:
                raise RuntimeError("Callback ended its savepoint")
            if session.get_nested_transaction() is not savepoint:
                raise RuntimeError("Callback left a nested transaction open")
        finally:
            event.remove(session.sync_session,"before_commit",prevent_commit)

def _require_owned_savepoint(session,owned):
    if owned is None or not owned.is_active or session.get_nested_transaction() is not owned:
        raise RuntimeError("Callback ended or replaced its savepoint")


def _preflight_savepoint_callback(callback):
    if not callable(callback):raise TypeError("Callback required")
    for candidate in (callback,getattr(callback,"__call__",None)):
        if inspect.isgeneratorfunction(candidate) or inspect.isasyncgenfunction(candidate):
            raise TypeError("Expected asynchronous completed callback")


async def async_savepoint(session,callback):
    _preflight_savepoint_callback(callback)
    async with async_savepoint_scope(session):
        owned=session.get_nested_transaction()
        result=await async_call(callback,session)
        _require_owned_savepoint(session,owned)
        await session.flush()
        return result

async def async_savepoint_named(session,callbacks,*,seconds=None):
    """Execute named callbacks within one savepoint of the caller's transaction."""
    from collections.abc import Mapping
    if not isinstance(callbacks,Mapping) or not 1<=len(callbacks)<=100:
        raise ValueError("Invalid named callback selection")
    entries=tuple(callbacks.items())
    if any(not isinstance(name,str) or not name.strip() or len(name)>128 or
           any(ord(ch)<32 or ord(ch)==127 for ch in name) or not callable(callback)
           for name,callback in entries):
        raise ValueError("Invalid named callback")
    names=tuple(name for name,_ in entries)
    if len(set(names))!=len(names):raise ValueError("Duplicate callback name")
    results=await async_savepoint_batch(session,tuple(callback for _,callback in entries),seconds=seconds)
    return dict(zip(names,results,strict=True))


async def async_savepoint_batch(session,callbacks,*,seconds=None):
    import asyncio,math
    if seconds is not None and (type(seconds) not in (int,float) or not 0<seconds<=3600 or not math.isfinite(seconds)):
        raise ValueError("Invalid savepoint timeout")
    if not isinstance(callbacks,(tuple,list)) or not 1<=len(callbacks)<=100 or any(not callable(cb) for cb in callbacks):
        raise ValueError("Invalid callback selection")
    callbacks=tuple(callbacks)
    for callback in callbacks:
        for candidate in (callback,getattr(callback,"__call__",None)):
            if inspect.isgeneratorfunction(candidate) or inspect.isasyncgenfunction(candidate):
                raise TypeError("Expected asynchronous completed callback")
    async with async_savepoint_scope(session):
        owned=session.get_nested_transaction()
        results=[]
        timer=asyncio.timeout(seconds)
        async with timer:
            for callback in callbacks:
                results.append(await async_call(callback,session))
                _require_owned_savepoint(session,owned)
                await session.flush()
                if timer.expired():raise TimeoutError("Savepoint deadline exceeded")
        if timer.expired():raise TimeoutError("Savepoint deadline exceeded")
        return tuple(results)

async def async_savepoint_authorized(session,callback,*,actor,authorize):
    if actor is None or not callable(authorize):raise PermissionError("Savepoint denied")
    _preflight_savepoint_callback(callback)
    for candidate in (authorize,getattr(authorize,"__call__",None)):
        if inspect.isgeneratorfunction(candidate) or inspect.isasyncgenfunction(candidate):
            raise PermissionError("Savepoint denied")
    decision=authorize(actor)
    if inspect.isawaitable(decision):decision=await decision
    if inspect.iscoroutine(decision):decision.close()
    elif inspect.isasyncgen(decision):await decision.aclose()
    elif inspect.isgenerator(decision):decision.close()
    if decision is not True:raise PermissionError("Savepoint denied")
    return await async_savepoint(session,callback)

async def async_savepoint_timeout(session,callback,*,seconds=30):
    import asyncio,math
    if type(seconds) not in (int,float) or not 0<seconds<=3600 or not math.isfinite(seconds):
        raise ValueError("Invalid savepoint timeout")
    _preflight_savepoint_callback(callback)
    async with async_savepoint_scope(session):
        owned=session.get_nested_transaction()
        timer=asyncio.timeout(seconds)
        async with timer:
            result=await async_call(callback,session)
            _require_owned_savepoint(session,owned)
            await session.flush()
        if timer.expired():raise TimeoutError("Savepoint deadline exceeded")
        return result

async def async_ping(engine):
    if not isinstance(engine,AsyncEngine):raise TypeError('AsyncEngine required')
    async with engine.connect() as connection:
        result=await connection.execute(text('SELECT 1'))
        try:return result.scalar_one()==1
        finally:result.close()

async def async_select_rows(session,statement,*,limit=1000):
    from sqlalchemy.sql import Select
    if not isinstance(statement,Select) or type(limit) is not int or not 1<=limit<=10000:raise ValueError('Expected bounded SELECT')
    bounded=_bounded_select(statement,limit)
    _index_projection_keys(statement)
    if bounded._limit_clause.value==0:return []
    result=await session.stream(bounded);rows=[]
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
            try:
                if getattr(app.state,attribute,None) is factory:
                    delattr(app.state,attribute)
            finally:
                await engine.dispose()
    return lifespan


def _bounded_select(statement,limit):
    from sqlalchemy.sql import Select
    if not isinstance(statement,Select) or type(limit) is not int or not 1<=limit<=10000:
        raise ValueError("Expected bounded SELECT")
    cap=limit+1
    if statement._limit_clause is not None:
        existing=getattr(statement._limit_clause,"value",None)
        if type(existing) is not int or existing<0:raise ValueError("Expected static query limit")
        cap=min(cap,existing)
    if statement._fetch_clause is not None:raise ValueError("FETCH clause unsupported")
    if statement._offset_clause is not None:
        offset=getattr(statement._offset_clause,"value",None)
        if type(offset) is not int or not 0<=offset<2**63:
            raise ValueError("Expected static query offset")
    return statement.limit(cap)


async def async_stream_rows(session,statement,*,limit=1000):
    bounded=_bounded_select(statement,limit)
    _index_projection_keys(statement)
    if bounded._limit_clause.value==0:return
    result=await session.stream(bounded)
    count=0
    try:
        async for row in result.mappings():
            count+=1
            if count>limit:raise ValueError("Row budget exceeded")
            yield dict(row)
    finally:await result.close()


async def async_first_row(session,statement):
    from contextlib import aclosing
    from sqlalchemy.sql import Select
    if not isinstance(statement,Select):raise ValueError("Expected SELECT")
    # First-row lookup deliberately truncates; preserve an explicit LIMIT 0.
    bounded=_bounded_select(statement,1)
    _index_projection_keys(statement)
    if bounded._limit_clause.value==0:return None
    bounded=bounded.limit(1)
    async with aclosing(async_stream_rows(session,bounded,limit=1)) as rows:
        return await anext(rows,None)


async def async_sole_row(session,statement):
    from contextlib import aclosing
    async with aclosing(async_stream_rows(session,statement,limit=2)) as rows:
        first=await anext(rows,None)
        if first is None or await anext(rows,None) is not None:
            raise ValueError("Expected exactly one row")
        return first


async def async_exists(session,statement):
    return await async_first_row(session,statement) is not None


def _require_scalar_projection(statement):
    from sqlalchemy.sql import Select
    if not isinstance(statement,Select) or len(statement.selected_columns)!=1:
        raise ValueError("Expected one projected column")


async def async_scalar_value(session,statement):
    _require_scalar_projection(statement)
    row=await async_sole_row(session,statement)
    if len(row)!=1:raise ValueError("Expected one projected column")
    return next(iter(row.values()))


async def async_scalar_map(session,statements):
    """Read exactly one scalar from each selected SELECT in caller order."""
    from collections.abc import Mapping
    if not isinstance(statements,Mapping) or not 1<=len(statements)<=100:
        raise ValueError("Invalid statement mapping")
    entries=tuple(statements.items())
    if any(not isinstance(name,str) or not name.strip() or len(name)>128 or
           any(ord(ch)<32 or ord(ch)==127 for ch in name) for name,_ in entries):
        raise ValueError("Invalid statement name")
    if len({name for name,_ in entries})!=len(entries):raise ValueError("Duplicate statement name")
    for _,statement in entries:
        _require_scalar_projection(statement)
        _bounded_select(statement,2)
        _index_projection_keys(statement)
    return {name:await async_scalar_value(session,statement) for name,statement in entries}


async def async_pluck(session,statement,*,limit=1000):
    from contextlib import aclosing
    _require_scalar_projection(statement)
    values=[]
    async with aclosing(async_stream_rows(session,statement,limit=limit)) as rows:
        async for row in rows:
            if len(row)!=1:raise ValueError("Expected one projected column")
            values.append(next(iter(row.values())))
    return values


def _index_projection_keys(statement):
    from sqlalchemy.sql.elements import Label
    # SQLAlchemy disambiguates selected_columns.keys() even for duplicate
    # explicit labels, but the returned row mapping still has ambiguous keys.
    seen=set()
    for projected_key,column in zip(statement.selected_columns.keys(),statement.selected_columns,strict=True):
        if isinstance(column,Label) and column.name in seen:
            raise ValueError("Ambiguous projected column labels")
        seen.add(projected_key)
        if isinstance(column,Label):seen.add(column.name)
    return set(statement.selected_columns.keys())


async def async_index_rows(session,statement,identity,*,limit=1000):
    from contextlib import aclosing
    if not isinstance(identity,str) or not identity:raise ValueError("Invalid identity column")
    _bounded_select(statement,limit)
    keys=_index_projection_keys(statement)
    if identity not in keys:
        raise ValueError("Missing identity column")
    result={}
    async with aclosing(async_stream_rows(session,statement,limit=limit)) as rows:
        async for row in rows:
            key=row.get(identity)
            try:valid=key is not None and key not in result
            except TypeError:valid=False
            if not valid:raise ValueError("Duplicate or missing identity")
            result[key]=row
    return result


def _prepare_named_sql_operations(operations,expected_counts):
    """Preflight SQL operations and construct completed async callbacks."""
    from collections.abc import Mapping
    from sqlalchemy.sql import Executable
    if not isinstance(operations,Mapping) or not 1<=len(operations)<=100:
        raise ValueError("Invalid named transaction operations")
    if expected_counts is None:expected_counts={}
    if not isinstance(expected_counts,Mapping) or any(name not in operations or type(count) is not int or count<0 for name,count in expected_counts.items()):
        raise ValueError("Invalid expected row counts")
    expected_counts=dict(expected_counts)
    entries=tuple(operations.items())
    prepared={}
    for name,item in entries:
        if not isinstance(name,str) or not name.strip() or len(name)>128 or any(ord(ch)<32 or ord(ch)==127 for ch in name):
            raise ValueError("Invalid operation name")
        if not isinstance(item,(tuple,list)) or len(item)!=2 or not isinstance(item[0],Executable) or not isinstance(item[1],Mapping):
            raise ValueError("Invalid transaction operation")
        if name in prepared:raise ValueError("Duplicate operation name")
        statement,parameters=item[0],dict(item[1])
        expected=expected_counts.get(name)
        async def execute(session,statement=statement,parameters=parameters,expected=expected):
            result=await session.execute(statement,parameters)
            try:count=result.rowcount
            finally:result.close()
            if expected is not None and count!=expected:raise ValueError("Unexpected row count")
            return count
        prepared[name]=execute
    return prepared


async def async_execute_named_transaction(factory,operations,*,seconds=None,expected_counts=None):
    """Execute named SQLAlchemy statement/parameter pairs atomically."""
    prepared=_prepare_named_sql_operations(operations,expected_counts)
    return await async_transaction_named(factory,prepared,seconds=seconds)


async def async_execute_named_savepoint(session,operations,*,seconds=None,expected_counts=None):
    """Execute named SQL operations within a caller-owned transaction savepoint."""
    prepared=_prepare_named_sql_operations(operations,expected_counts)
    return await async_savepoint_named(session,prepared,seconds=seconds)


async def async_transaction_named(factory,callbacks,*,seconds=None):
    """Execute a named callback batch under one owned transaction."""
    from collections.abc import Mapping
    if not isinstance(callbacks,Mapping) or not 1<=len(callbacks)<=100:
        raise ValueError("Invalid named callback selection")
    entries=tuple(callbacks.items())
    if any(not isinstance(name,str) or not name.strip() or len(name)>128 or
           any(ord(ch)<32 or ord(ch)==127 for ch in name) or not callable(callback)
           for name,callback in entries):
        raise ValueError("Invalid named callback")
    names=tuple(name for name,_ in entries)
    if len(set(names))!=len(names):raise ValueError("Duplicate callback name")
    results=await async_transaction_batch(factory,tuple(callback for _,callback in entries),seconds=seconds)
    return dict(zip(names,results,strict=True))


async def async_transaction_batch(factory,callbacks,*,seconds=None):
    import asyncio,math
    if seconds is not None and (type(seconds) not in (int,float) or not 0<seconds<=3600 or not math.isfinite(seconds)):
        raise ValueError("Invalid transaction timeout")
    if not isinstance(callbacks,(tuple,list)) or not 1<=len(callbacks)<=100 or any(
            not callable(cb) for cb in callbacks):raise ValueError("Invalid callback selection")
    callbacks=tuple(callbacks)
    for callback in callbacks:
        for candidate in (callback,getattr(callback,"__call__",None)):
            if inspect.isgeneratorfunction(candidate) or inspect.isasyncgenfunction(candidate):
                raise TypeError("Expected asynchronous completed callback")
    from sqlalchemy import event
    async with async_transaction(factory) as session:
        transaction=session.get_transaction()
        def prevent_commit(sync_session):
            if not sync_session.in_nested_transaction():
                raise RuntimeError("Callback must not commit batch transaction")
        event.listen(session.sync_session,"before_commit",prevent_commit)
        try:
            result=[]
            timer=asyncio.timeout(seconds)
            async with timer:
                for callback in callbacks:
                    result.append(await async_call(callback,session))
                    if transaction is None or not transaction.is_active or session.get_transaction() is not transaction:
                        raise RuntimeError("Callback ended its transaction")
                    if session.in_nested_transaction():
                        raise RuntimeError("Callback left a nested transaction open")
                    await session.flush()
                    if timer.expired():raise TimeoutError("Transaction deadline exceeded")
            if timer.expired():raise TimeoutError("Transaction deadline exceeded")
            return tuple(result)
        finally:
            event.remove(session.sync_session,"before_commit",prevent_commit)


async def async_transaction_timeout(factory,callback,*,seconds=30):
    import asyncio,math
    if type(seconds) not in (int,float) or not 0<seconds<=3600 or not math.isfinite(seconds):
        raise ValueError("Invalid timeout")
    # Check owned timeout before the transaction context commits.
    async def timed(session):
        owned=session.get_transaction()
        timer=asyncio.timeout(seconds)
        async with timer:
            result=await async_call(callback,session)
            if owned is None or not owned.is_active or session.get_transaction() is not owned:
                raise RuntimeError("Callback ended its transaction")
            if session.in_nested_transaction():
                raise RuntimeError("Callback left a nested transaction open")
            await session.flush()
        if timer.expired():raise TimeoutError("Transaction deadline exceeded")
        return result
    if not callable(callback):raise TypeError("Callback required")
    return await async_run_transaction(factory,timed)


async def async_authorized_rows(session,statement,*,actor,authorize,limit=1000):
    _bounded_select(statement,limit)
    _index_projection_keys(statement)
    if actor is None or not callable(authorize):raise PermissionError("Query denied")
    decision=authorize(actor)
    if inspect.isawaitable(decision):decision=await decision
    if inspect.iscoroutine(decision):decision.close()
    elif inspect.isasyncgen(decision):await decision.aclose()
    elif inspect.isgenerator(decision):decision.close()
    if decision is not True:raise PermissionError("Query denied")
    return await async_select_rows(session,statement,limit=limit)


async def async_index_composite_rows(session,statement,fields,*,limit=1000):
    """Index projected rows by a complete composite identity."""
    from contextlib import aclosing
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=16 or any(not isinstance(k,str) or not k for k in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid identity fields")
    fields=tuple(fields)
    _bounded_select(statement,limit)
    keys=_index_projection_keys(statement)
    if not set(fields)<=set(keys):raise ValueError("Missing identity columns")
    output={}
    async with aclosing(async_stream_rows(session,statement,limit=limit)) as rows:
        async for row in rows:
            key=tuple(row[k] for k in fields)
            try:valid=all(v is not None for v in key) and key not in output
            except TypeError:valid=False
            if not valid:raise ValueError("Duplicate or invalid composite identity")
            output[key]=row
    return output

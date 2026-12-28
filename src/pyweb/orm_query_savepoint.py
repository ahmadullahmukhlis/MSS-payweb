from contextlib import contextmanager
from collections.abc import Mapping
from inspect import iscoroutinefunction
from sqlalchemy.orm import Session

def _operation(operation):
    if not callable(operation) or iscoroutinefunction(operation):raise TypeError("Expected synchronous operation")

def _admit(session,operation):
    _operation(operation)
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    if session.new or session.dirty or session.deleted:raise RuntimeError("Flush pending changes before isolated operation")

def _outer_transaction(session):
    if isinstance(session,Session):
        connection=session.connection()
        if connection.dialect.name=="sqlite" and not connection.connection.driver_connection.in_transaction:
            connection.exec_driver_sql("BEGIN")

@contextmanager
def savepoint(session):
    """Isolate an operation in a nested SQLAlchemy transaction."""
    _outer_transaction(session)
    with session.begin_nested():
        yield session

def execute_isolated(session, operation, *args, **kwargs):
    from .orm_tools import sync_call
    _operation(operation)
    with savepoint(session):
        return sync_call(operation,session,*args,**kwargs)

def savepoint_policy(*,maximum=100,recover=()):
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid batch budget")
    if not isinstance(recover,tuple) or len(recover)>100 or any(not isinstance(e,type) or not issubclass(e,Exception) for e in recover):raise TypeError("Expected recoverable exception types")
    return {"maximum":maximum,"recover":recover}

def savepoint_operations(operations,*,maximum=100):
    from itertools import islice
    savepoint_policy(maximum=maximum)
    if isinstance(operations,(str,bytes,Mapping)):raise ValueError("Invalid operations")
    try:rows=tuple(islice(iter(operations),maximum+1))
    except TypeError:raise ValueError("Invalid operations") from None
    if len(rows)>maximum or any(not isinstance(row,(tuple,list)) or len(row)!=2 or not isinstance(row[0],str) or not 1<=len(row[0])<=200 or not row[0].isprintable() or not row[0].strip() or not callable(row[1]) for row in rows):raise ValueError("Invalid operations")
    if len({key for key,_ in rows})!=len(rows):raise ValueError("Duplicate operation")
    return tuple((key,operation) for key,operation in rows)

def savepoint_checked(session,operation):
    from .orm_tools import sync_call
    _admit(session,operation)
    with savepoint(session):
        result=sync_call(operation,session)
        session.flush()
        return result

def savepoint_attempt(session,operation,*,recover=()):
    savepoint_policy(recover=recover)
    _admit(session,operation)
    try:return {"ok":True,"result":savepoint_checked(session,operation)}
    except recover as exc:return {"ok":False,"error":type(exc).__name__}

def savepoint_batch(session,operations,*,maximum=100,recover=()):
    policy=savepoint_policy(maximum=maximum,recover=recover)
    rows=savepoint_operations(operations,maximum=policy["maximum"])
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    if session.new or session.dirty or session.deleted:raise RuntimeError("Flush pending changes before isolated batch")
    for _,operation in rows:_operation(operation)
    return {key:savepoint_attempt(session,operation,recover=recover) for key,operation in rows}

def savepoint_batch_summary(results):
    if not isinstance(results,dict) or any(not isinstance(row,dict) or type(row.get("ok")) is not bool for row in results.values()):raise ValueError("Invalid outcomes")
    return {"completed":tuple(k for k,v in results.items() if v["ok"]),"failed":tuple(k for k,v in results.items() if not v["ok"])}

def savepoint_retry_failed(session,operations,results,*,maximum=100,recover=()):
    rows=dict(savepoint_operations(operations,maximum=maximum))
    failed=savepoint_batch_summary(results)["failed"]
    if rows.keys()!=results.keys():raise ValueError("Operation inventory changed")
    return {**results,**savepoint_batch(session,((k,rows[k]) for k in failed),maximum=maximum,recover=recover)}

def savepoint_require_complete(results):
    if savepoint_batch_summary(results)["failed"]:raise RuntimeError("Isolated batch incomplete")
    return results

def savepoint_authorized_batch(session,operations,*,actor,authorize,maximum=100,recover=()):
    from .orm_tools import sync_call
    rows=savepoint_operations(operations,maximum=maximum)
    for _,operation in rows:_operation(operation)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,key) is not True for key,_ in rows):raise PermissionError("Batch denied")
    return savepoint_batch(session,rows,maximum=maximum,recover=recover)

def savepoint_transaction_batch(db,operations,*,maximum=100,recover=(),require_complete=False):
    if type(require_complete) is not bool:raise ValueError("Invalid completion policy")
    savepoint_policy(maximum=maximum,recover=recover)
    rows=savepoint_operations(operations,maximum=maximum)
    for _,operation in rows:_operation(operation)
    with db.transaction() as session:
        results=savepoint_batch(session,rows,maximum=maximum,recover=recover)
        return savepoint_require_complete(results) if require_complete else results


async def savepoint_async_batch(session,operations,*,maximum=100,recover=()):
    """Run independent operations in savepoints inside an active transaction.

    Recover only explicitly selected exceptions. The caller owns the outer
    transaction and must roll it back on unrecoverable errors.
    """
    from sqlalchemy.ext.asyncio import AsyncSession
    from .database_async_session import async_savepoint_scope
    from inspect import isawaitable
    savepoint_policy(maximum=maximum,recover=recover)
    rows=tuple((key,fn) for key,fn in savepoint_operations(operations,maximum=maximum))
    if not isinstance(session,AsyncSession) or not session.in_transaction():
        raise RuntimeError("Active AsyncSession transaction required")
    if session.new or session.dirty or session.deleted:
        raise RuntimeError("Flush pending changes before isolated batch")
    results={}
    for key,operation in rows:
        try:
            async with async_savepoint_scope(session):
                value=operation(session)
                if isawaitable(value):value=await value
                await session.flush()
            results[key]={"ok":True,"result":value}
        except recover as exc:
            results[key]={"ok":False,"error":type(exc).__name__}
    return results


async def savepoint_async_authorized_batch(session,operations,*,actor,authorize,maximum=100,recover=()):
    """Authorize each named operation before executing any isolated work."""
    from inspect import isawaitable
    savepoint_policy(maximum=maximum,recover=recover)
    rows=tuple(savepoint_operations(operations,maximum=maximum))
    if actor is None or not callable(authorize):raise PermissionError("Batch denied")
    for key,_ in rows:
        decision=authorize(actor,key)
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Batch denied")
    return await savepoint_async_batch(session,rows,maximum=maximum,recover=recover)

from sqlalchemy import update

def update_pivot(connection,table,parent_column,related_column,parent_id,related_id,values,*,allowed):
    if parent_column==related_column or parent_column not in table.c or related_column not in table.c or parent_id is None or related_id is None:
        raise ValueError("Invalid pivot identity")
    if not isinstance(values,dict) or not values or any(k not in allowed or k not in table.c or k in (parent_column,related_column) for k in values):
        raise ValueError("Invalid pivot attributes")
    result=connection.execute(update(table).where(table.c[parent_column]==parent_id,table.c[related_column]==related_id).values(**values))
    return result.rowcount

def pivot_columns(table,parent_column,related_column,allowed):
    if parent_column==related_column or parent_column not in table.c or related_column not in table.c:
        raise ValueError("Invalid pivot columns")
    if not isinstance(allowed,(list,tuple,set,frozenset)) or not allowed or any(not isinstance(k,str) or k not in table.c or k in (parent_column,related_column) for k in allowed):
        raise ValueError("Invalid attribute allowlist")
    return frozenset(allowed)

def pivot_attribute_plan(table,parent_column,related_column,entries,*,allowed,maximum=100):
    from itertools import islice
    fields=pivot_columns(table,parent_column,related_column,allowed)
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid batch limit")
    rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum:raise ValueError("Batch exceeds limit")
    result=[];seen=set()
    for key,values in rows:
        if key is None or key in seen or not isinstance(values,dict) or not values or not values.keys()<=fields:raise ValueError("Invalid pivot entry")
        seen.add(key);result.append((key,dict(values)))
    return tuple(result)

def pivot_attribute_read(connection,table,parent_column,related_column,parent_id,related_id,*,allowed):
    from sqlalchemy import select
    fields=pivot_columns(table,parent_column,related_column,allowed)
    if parent_id is None or related_id is None:raise ValueError("Missing identity")
    row=connection.execute(select(*(table.c[k] for k in sorted(fields))).where(table.c[parent_column]==parent_id,table.c[related_column]==related_id)).mappings().one_or_none()
    return None if row is None else dict(row)

def pivot_attribute_required(connection,table,parent_column,related_column,parent_id,related_id,values,*,allowed):
    count=update_pivot(connection,table,parent_column,related_column,parent_id,related_id,values,allowed=allowed)
    if count!=1:raise LookupError("Expected exactly one pivot row")
    return count

def pivot_attribute_batch(connection,table,parent_column,related_column,parent_id,entries,*,allowed,maximum=100):
    if parent_id is None or not connection.in_transaction():raise RuntimeError("Active transaction and parent required")
    rows=pivot_attribute_plan(table,parent_column,related_column,entries,allowed=allowed,maximum=maximum)
    with connection.begin_nested():
        for key,values in rows:pivot_attribute_required(connection,table,parent_column,related_column,parent_id,key,values,allowed=allowed)
    return len(rows)

def pivot_attribute_authorized(connection,table,parent_column,related_column,parent_id,entries,*,allowed,actor,authorize,maximum=100):
    from .orm_tools import sync_call
    rows=pivot_attribute_plan(table,parent_column,related_column,entries,allowed=allowed,maximum=maximum)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,parent_id,key,dict(values)) is not True for key,values in rows):raise PermissionError("Pivot update denied")
    return pivot_attribute_batch(connection,table,parent_column,related_column,parent_id,rows,allowed=allowed,maximum=maximum)

def pivot_attribute_compare(connection,table,parent_column,related_column,parent_id,related_id,expected,values,*,allowed):
    fields=pivot_columns(table,parent_column,related_column,allowed)
    if parent_id is None or related_id is None or not isinstance(expected,dict) or not expected or not expected.keys()<=fields or not isinstance(values,dict) or not values or not values.keys()<=fields:raise ValueError("Invalid comparison")
    stmt=update(table).where(table.c[parent_column]==parent_id,table.c[related_column]==related_id,*(table.c[k]==v for k,v in expected.items())).values(**values)
    return connection.execute(stmt).rowcount==1

def pivot_attribute_diff(previous,current):
    if not isinstance(previous,dict) or not isinstance(current,dict):raise ValueError("Expected attribute mappings")
    return {k:v for k,v in current.items() if k not in previous or previous[k]!=v}

def pivot_attribute_patch(connection,table,parent_column,related_column,parent_id,related_id,values,*,allowed):
    fields=pivot_columns(table,parent_column,related_column,allowed)
    if not isinstance(values,dict) or not values.keys()<=fields:raise ValueError("Invalid attributes")
    current=pivot_attribute_read(connection,table,parent_column,related_column,parent_id,related_id,allowed=fields)
    if current is None:raise LookupError("Missing pivot row")
    changes=pivot_attribute_diff(current,values)
    if not changes:return False
    if not pivot_attribute_compare(connection,table,parent_column,related_column,parent_id,related_id,current,changes,allowed=fields):raise RuntimeError("Pivot row changed")
    return True

def pivot_attribute_summary(table,parent_column,related_column,entries,*,allowed,maximum=100):
    rows=pivot_attribute_plan(table,parent_column,related_column,entries,allowed=allowed,maximum=maximum)
    return {"rows":len(rows),"fields":tuple(sorted({k for _,v in rows for k in v}))}


async def pivot_attribute_async_batch(connection,table,parent_column,related_column,parent_id,entries,*,allowed,actor,authorize,maximum=100):
    """Validate, authorize, and update exactly one pivot row per entry."""
    from sqlalchemy.ext.asyncio import AsyncConnection
    from inspect import isawaitable
    from copy import deepcopy
    if parent_id is None or not isinstance(connection,AsyncConnection) or not connection.in_transaction():
        raise RuntimeError("Active transaction and parent required")
    rows=deepcopy(pivot_attribute_plan(table,parent_column,related_column,entries,allowed=allowed,maximum=maximum))
    if actor is None or not callable(authorize):raise PermissionError("Pivot update denied")
    for key,values in rows:
        decision=authorize(actor,parent_id,key,deepcopy(values))
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Pivot update denied")
    if connection.dialect.name=="sqlite":
        def ensure_outer(sync):
            if not sync.connection.driver_connection.in_transaction:sync.exec_driver_sql("BEGIN")
        await connection.run_sync(ensure_outer)
    async with connection.begin_nested():
        for key,values in rows:
            result=await connection.execute(update(table).where(table.c[parent_column]==parent_id,table.c[related_column]==key).values(**values))
            if result.rowcount!=1:raise LookupError("Expected exactly one pivot row")
    return len(rows)

from sqlalchemy import delete

def detach_rows(connection,table,parent_column,related_column,parent_id,related_ids):
    ids=tuple(dict.fromkeys(related_ids))
    if parent_id is None or None in ids or len(ids)>1000 or parent_column==related_column or parent_column not in table.c or related_column not in table.c:
        raise ValueError("Invalid pivot detachment")
    if not ids: return 0
    result=connection.execute(delete(table).where(table.c[parent_column]==parent_id,table.c[related_column].in_(ids)))
    return result.rowcount

def detachment_selection(values,*,maximum=1000):
    from itertools import islice
    if isinstance(values,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid selection")
    rows=tuple(islice(values,maximum+1))
    if len(rows)>maximum or any(v is None for v in rows) or len(set(rows))!=len(rows):raise ValueError("Invalid identities")
    return rows

def detachment_columns(table,parent_column,related_column,parent_id):
    if parent_id is None or parent_column==related_column or parent_column not in table.c or related_column not in table.c:raise ValueError("Invalid pivot scope")
    return table.c[parent_column],table.c[related_column]

def detachment_plan(connection,table,parent_column,related_column,parent_id,ids):
    from sqlalchemy import select
    p,k=detachment_columns(table,parent_column,related_column,parent_id)
    ids=detachment_selection(ids)
    present=set(connection.scalars(select(k).where(p==parent_id,k.in_(ids))))
    return {"present":tuple(i for i in ids if i in present),"missing":tuple(i for i in ids if i not in present)}

def detachment_require_present(plan):
    if plan["missing"]:raise LookupError("Pivot row missing")
    return plan["present"]

def detachment_atomic(connection,table,parent_column,related_column,parent_id,ids):
    if not connection.in_transaction():raise RuntimeError("Active transaction required")
    p,k=detachment_columns(table,parent_column,related_column,parent_id)
    ids=detachment_selection(ids)
    if connection.dialect.name=="sqlite" and not connection.connection.driver_connection.in_transaction:
        connection.exec_driver_sql("BEGIN")
    with connection.begin_nested():
        n=connection.execute(delete(table).where(p==parent_id,k.in_(ids))).rowcount if ids else 0
        if n!=len(ids):raise LookupError("Pivot selection changed")
    return n

def detachment_authorize(parent_id,ids,*,actor,authorize):
    from .orm_tools import sync_call
    ids=detachment_selection(ids)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,parent_id,key) is not True for key in ids):raise PermissionError("Detachment denied")
    return ids

def detachment_authorized(connection,table,parent_column,related_column,parent_id,ids,*,actor,authorize):
    ids=detachment_authorize(parent_id,ids,actor=actor,authorize=authorize)
    return detachment_atomic(connection,table,parent_column,related_column,parent_id,ids)

def detachment_report(plan):
    return {"present":len(plan["present"]),"missing":len(plan["missing"]),"complete":not plan["missing"]}

def detachment_remaining(connection,table,parent_column,related_column,parent_id,*,maximum=1000):
    from sqlalchemy import select
    p,k=detachment_columns(table,parent_column,related_column,parent_id)
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid inventory budget")
    rows=tuple(connection.scalars(select(k).where(p==parent_id).order_by(k).limit(maximum+1)))
    if len(rows)>maximum:raise ValueError("Inventory exceeds budget")
    return detachment_selection(rows,maximum=maximum)

def detachment_all(connection,table,parent_column,related_column,parent_id,*,actor,authorize,confirmed=False,maximum=1000):
    if confirmed is not True:raise PermissionError("Explicit confirmation required")
    if not connection.in_transaction():raise RuntimeError("Active transaction required")
    ids=detachment_remaining(connection,table,parent_column,related_column,parent_id,maximum=maximum)
    return detachment_authorized(connection,table,parent_column,related_column,parent_id,ids,actor=actor,authorize=authorize)


async def detachment_async_authorized(connection,table,parent_column,related_column,parent_id,ids,*,actor,authorize):
    """Authorize the full selection and roll back if any requested row is absent."""
    from sqlalchemy.ext.asyncio import AsyncConnection
    from inspect import isawaitable
    if not isinstance(connection,AsyncConnection) or not connection.in_transaction():
        raise RuntimeError("Active AsyncConnection transaction required")
    p,k=detachment_columns(table,parent_column,related_column,parent_id)
    ids=detachment_selection(ids)
    if actor is None or not callable(authorize):raise PermissionError("Detachment denied")
    for key in ids:
        decision=authorize(actor,parent_id,key)
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Detachment denied")
    if connection.dialect.name=="sqlite":
        def ensure_outer(sync):
            if not sync.connection.driver_connection.in_transaction:sync.exec_driver_sql("BEGIN")
        await connection.run_sync(ensure_outer)
    async with connection.begin_nested():
        count=(await connection.execute(delete(table).where(p==parent_id,k.in_(ids)))).rowcount if ids else 0
        if count!=len(ids):raise LookupError("Pivot selection changed")
    return count

from sqlalchemy import insert

def attach_rows(connection, table, parent_column, related_column, parent_id, related_ids):
    from itertools import islice
    if isinstance(related_ids,(str,bytes)):raise ValueError("Expected related identities")
    rows=tuple(islice(related_ids,1001))
    if len(rows)>1000:raise ValueError("Attachment budget exceeded")
    ids=tuple(dict.fromkeys(rows))
    if parent_id is None or None in ids or len(ids)>1000 or parent_column==related_column or parent_column not in table.c or related_column not in table.c:
        raise ValueError("Invalid pivot attachment")
    if not ids: return 0
    connection.execute(insert(table),[{parent_column:parent_id,related_column:key} for key in ids])
    return len(ids)

def attachment_ids(values,*,maximum=1000):
    from itertools import islice
    if isinstance(values,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid attachment inventory")
    rows=tuple(islice(values,maximum+1))
    if len(rows)>maximum or any(v is None for v in rows) or len(set(rows))!=len(rows):raise ValueError("Invalid or duplicate identity")
    return rows

def attachment_columns(table,parent_column,related_column,allowed=()):
    if parent_column==related_column or parent_column not in table.c or related_column not in table.c:raise ValueError("Invalid pivot columns")
    if not isinstance(allowed,(tuple,list,set,frozenset)) or any(k not in table.c or k in (parent_column,related_column) for k in allowed):raise ValueError("Invalid attribute policy")
    return frozenset(allowed)

def attachment_entries(table,parent_column,related_column,parent_id,entries,*,allowed=(),maximum=1000):
    from itertools import islice
    fields=attachment_columns(table,parent_column,related_column,allowed)
    if parent_id is None or type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid attachment policy")
    rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum:raise ValueError("Too many attachments")
    attachment_ids((k for k,_ in rows),maximum=maximum)
    result=[]
    for key,attrs in rows:
        if not isinstance(attrs,dict) or not attrs.keys()<=fields:raise ValueError("Invalid attributes")
        result.append({parent_column:parent_id,related_column:key,**attrs})
    return tuple(result)

def attachment_existing(connection,table,parent_column,related_column,parent_id,identities):
    from sqlalchemy import select
    attachment_columns(table,parent_column,related_column)
    if parent_id is None:raise ValueError("Invalid parent")
    ids=attachment_ids(identities)
    return frozenset(connection.scalars(select(table.c[related_column]).where(table.c[parent_column]==parent_id,table.c[related_column].in_(ids))))

def attachment_plan(connection,table,parent_column,related_column,parent_id,identities):
    ids=attachment_ids(identities)
    existing=attachment_existing(connection,table,parent_column,related_column,parent_id,ids)
    return {"existing":tuple(k for k in ids if k in existing),"missing":tuple(k for k in ids if k not in existing)}

def attachment_insert(connection,table,parent_column,related_column,parent_id,entries,*,allowed=(),maximum=1000):
    if not connection.in_transaction():raise RuntimeError("Active transaction required")
    rows=attachment_entries(table,parent_column,related_column,parent_id,entries,allowed=allowed,maximum=maximum)
    if connection.dialect.name=="sqlite" and not connection.connection.driver_connection.in_transaction:
        connection.exec_driver_sql("BEGIN")
    with connection.begin_nested():
        for row in rows:connection.execute(insert(table).values(**row))
    return len(rows)

def attachment_authorized(connection,table,parent_column,related_column,parent_id,entries,*,actor,authorize,allowed=(),maximum=1000):
    from .orm_tools import sync_call
    rows=attachment_entries(table,parent_column,related_column,parent_id,entries,allowed=allowed,maximum=maximum)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,parent_id,row[related_column],{k:v for k,v in row.items() if k not in (parent_column,related_column)}) is not True for row in rows):raise PermissionError("Attachment denied")
    return attachment_insert(connection,table,parent_column,related_column,parent_id,((row[related_column],{k:v for k,v in row.items() if k not in (parent_column,related_column)}) for row in rows),allowed=allowed,maximum=maximum)

def attachment_missing(connection,table,parent_column,related_column,parent_id,identities):
    plan=attachment_plan(connection,table,parent_column,related_column,parent_id,identities)
    return attachment_insert(connection,table,parent_column,related_column,parent_id,((k,{}) for k in plan["missing"]))

def attachment_require_absent(connection,table,parent_column,related_column,parent_id,identities):
    plan=attachment_plan(connection,table,parent_column,related_column,parent_id,identities)
    if plan["existing"]:raise ValueError("Attachment already exists")
    return plan["missing"]

def attachment_summary(table,parent_column,related_column,parent_id,entries,*,allowed=()):
    rows=attachment_entries(table,parent_column,related_column,parent_id,entries,allowed=allowed)
    return {"count":len(rows),"attributes":tuple(sorted({k for row in rows for k in row if k not in (parent_column,related_column)}))}


async def attachment_async_authorized(connection,table,parent_column,related_column,parent_id,entries,*,actor,authorize,allowed=(),maximum=1000):
    """Authorize all pivot rows before transactional insertion using AsyncConnection."""
    from sqlalchemy.ext.asyncio import AsyncConnection
    from inspect import isawaitable
    from copy import deepcopy
    if not isinstance(connection,AsyncConnection) or not connection.in_transaction():
        raise RuntimeError("Active async connection transaction required")
    if actor is None or not callable(authorize):raise PermissionError("Attachment denied")
    rows=deepcopy(attachment_entries(table,parent_column,related_column,parent_id,entries,allowed=allowed,maximum=maximum))
    for row in rows:
        attrs={k:deepcopy(v) for k,v in row.items() if k not in (parent_column,related_column)}
        decision=authorize(actor,parent_id,row[related_column],attrs)
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Attachment denied")
    if connection.dialect.name=="sqlite":
        def ensure_outer(sync):
            if not sync.connection.driver_connection.in_transaction:sync.exec_driver_sql("BEGIN")
        await connection.run_sync(ensure_outer)
    async with connection.begin_nested():
        for row in rows:await connection.execute(insert(table).values(**row))
    return len(rows)

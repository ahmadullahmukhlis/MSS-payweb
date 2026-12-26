from sqlalchemy import inspect
from itertools import islice

def insert_rows(session,model,rows,*,allowed,max_rows=1000,required=()):
    if type(max_rows) is not int or not 1<=max_rows<=10000:raise ValueError("Invalid row budget")
    def fields(values):
        if isinstance(values,(str,bytes)):raise ValueError("Invalid field allowlist")
        raw=tuple(islice(values,1001))
        if len(raw)>1000 or any(not isinstance(n,str) or not n for n in raw):raise ValueError("Invalid field allowlist")
        return set(raw)
    permitted,required=fields(allowed),fields(required)
    if not permitted or not permitted<=set(inspect(model).column_attrs.keys()) or not required<=permitted:raise ValueError("Invalid field allowlist")
    validated=[]
    for values in rows:
        if len(validated)>=max_rows:raise ValueError("Row budget exceeded")
        if not isinstance(values,dict) or not set(values)<=permitted or not required<=values.keys():raise ValueError("Invalid row fields")
        validated.append(dict(values))
    records=[model(**values) for values in validated]
    session.add_all(records)
    session.flush()
    return records

def validate_row_budget(max_rows):
    if type(max_rows) is not int or not 1<=max_rows<=10000:raise ValueError("Invalid row budget")
    return max_rows

def mapped_fields(model):
    return tuple(inspect(model).column_attrs.keys())

def validate_fields(model,allowed):
    if not isinstance(allowed,(list,tuple,set,frozenset)) or not allowed or len(allowed)>100 or any(not isinstance(k,str) for k in allowed) or len(set(allowed))!=len(allowed) or not set(allowed)<=set(mapped_fields(model)):raise ValueError("Invalid field allowlist")
    return frozenset(allowed)

def prepare_rows(model,rows,*,allowed,required=(),max_rows=1000):
    validate_row_budget(max_rows)
    permitted=validate_fields(model,allowed);required=frozenset(required)
    if not required<=permitted:raise ValueError("Required fields outside allowlist")
    result=[]
    for row in rows:
        if len(result)>=max_rows:raise ValueError("Row budget exceeded")
        if not isinstance(row,dict) or not required<=row.keys()<=permitted:raise ValueError("Invalid row fields")
        result.append(dict(row))
    return tuple(result)

def row_field_counts(rows):
    from collections import Counter
    return dict(Counter(k for row in rows for k in row))

def require_unique_field(rows,field):
    seen=set()
    for row in rows:
        if field not in row or row[field] is None or row[field] in seen:raise ValueError("Missing or duplicate row key")
        seen.add(row[field])
    return rows

def prepare_insert_report(model,rows,**options):
    prepared=prepare_rows(model,rows,**options)
    return {"rows":prepared,"count":len(prepared),"fields":row_field_counts(prepared)}

def insert_checked(session,model,rows,*,allowed,required=(),max_rows=1000):
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    prepared=prepare_rows(model,rows,allowed=allowed,required=required,max_rows=max_rows)
    return insert_rows(session,model,prepared,allowed=allowed,max_rows=max_rows)

def insert_unique_rows(session,model,rows,*,allowed,key,max_rows=1000):
    prepared=prepare_rows(model,rows,allowed=allowed,required=[key],max_rows=max_rows)
    require_unique_field(prepared,key)
    return insert_checked(session,model,prepared,allowed=allowed,required=[key],max_rows=max_rows)

def insert_report(session,model,rows,**options):
    records=insert_checked(session,model,rows,**options)
    return {"inserted":len(records),"records":records}

def insertion_policy(model,*,allowed,required=(),max_rows=1000,unique=()):
    permitted=validate_fields(model,allowed);validate_row_budget(max_rows)
    if not isinstance(required,(tuple,list,set,frozenset)) or not isinstance(unique,(tuple,list,set,frozenset)) or not set(required)<=permitted or not set(unique)<=permitted:raise ValueError("Invalid insertion fields")
    return {"allowed":tuple(sorted(permitted)),"required":tuple(sorted(set(required))),"max_rows":max_rows,"unique":tuple(sorted(set(unique)))}

def insertion_validate(model,rows,policy):
    policy=insertion_policy(model,**policy)
    prepared=prepare_rows(model,rows,allowed=policy["allowed"],required=policy["required"],max_rows=policy["max_rows"])
    for field in policy["unique"]:require_unique_field(prepared,field)
    return prepared

def insertion_transform(model,rows,policy,transforms):
    from .orm_tools import sync_call
    policy=insertion_policy(model,**policy)
    if not isinstance(transforms,dict) or not transforms.keys()<=set(policy["allowed"]) or any(not callable(v) for v in transforms.values()):raise ValueError("Invalid transforms")
    prepared=insertion_validate(model,rows,policy)
    return insertion_validate(model,({k:sync_call(transforms[k],v) if k in transforms else v for k,v in row.items()} for row in prepared),policy)

def insertion_defaults(model,rows,policy,defaults):
    policy=insertion_policy(model,**policy)
    if not isinstance(defaults,dict) or not defaults.keys()<=set(policy["allowed"]):raise ValueError("Invalid defaults")
    prepared=prepare_rows(model,rows,allowed=policy["allowed"],max_rows=policy["max_rows"])
    return insertion_validate(model,({**defaults,**row} for row in prepared),policy)

def insertion_validate_callbacks(model,rows,policy,validators):
    from .orm_tools import sync_call
    policy=insertion_policy(model,**policy)
    if not isinstance(validators,dict) or not validators.keys()<=set(policy["allowed"]) or any(not callable(v) for v in validators.values()):raise ValueError("Invalid validators")
    prepared=insertion_validate(model,rows,policy)
    for row in prepared:
        if any(k in row and sync_call(check,row[k]) is not True for k,check in validators.items()):raise ValueError("Row validation failed")
    return prepared

def insertion_authorize(model,rows,policy,actor,authorize):
    from .orm_tools import sync_call
    prepared=insertion_validate(model,rows,policy)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,dict(row)) is not True for row in prepared):raise PermissionError("Insert denied")
    return prepared

def insertion_execute(session,model,rows,policy):
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    prepared=insertion_validate(model,rows,policy)
    with session.begin_nested():
        return insert_rows(session,model,prepared,allowed=policy["allowed"],required=policy["required"],max_rows=policy["max_rows"])

def insertion_transaction(db,model,rows,policy):
    prepared=insertion_validate(model,rows,policy)
    with db.transaction() as session:
        records=insertion_execute(session,model,prepared,policy)
        return len(records)

def insertion_chunks(session,model,rows,policy,*,chunk_size=100):
    if type(chunk_size) is not int or not 1<=chunk_size<=1000:raise ValueError("Invalid chunk size")
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    prepared=insertion_validate(model,rows,policy)
    result=[]
    with session.begin_nested():
        for start in range(0,len(prepared),chunk_size):
            result.extend(insert_rows(session,model,prepared[start:start+chunk_size],allowed=policy["allowed"],required=policy["required"],max_rows=policy["max_rows"]))
    return result

def insertion_plan_report(model,rows,policy):
    prepared=insertion_validate(model,rows,policy)
    return {"rows":len(prepared),"fields":row_field_counts(prepared),"unique":policy["unique"]}

def insert_return_fields(model,fields):
    return tuple(k for k in mapped_fields(model) if k in validate_fields(model,fields))

def insert_return_statement(model,fields):
    from sqlalchemy import insert
    return insert(model).returning(*(getattr(model,k) for k in insert_return_fields(model,fields)))

def insert_return_supported(session):
    return bool(getattr(session.get_bind().dialect,"insert_executemany_returning",False))

def insert_returning(session,model,rows,policy,*,fields):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    if not insert_return_supported(session):raise NotImplementedError("Bulk RETURNING unavailable")
    rows=insertion_validate(model,rows,policy);fields=insert_return_fields(model,fields)
    if not rows:return ()
    with session.begin_nested():
        result=session.execute(insert_return_statement(model,fields),list(rows)).mappings().all()
        if len(result)!=len(rows):raise RuntimeError("Insert row count mismatch")
        return tuple(dict(r) for r in result)

def insert_returning_chunks(session,model,rows,policy,*,fields,chunk_size=100):
    if type(chunk_size) is not int or not 1<=chunk_size<=1000:raise ValueError("Invalid chunk size")
    if not session.in_transaction():raise RuntimeError("Transaction required")
    prepared=insertion_validate(model,rows,policy);result=[]
    with session.begin_nested():
        for start in range(0,len(prepared),chunk_size):result.extend(insert_returning(session,model,prepared[start:start+chunk_size],policy,fields=fields))
    return tuple(result)

def insert_returning_authorized(session,model,rows,policy,*,fields,actor,authorize):
    prepared=insertion_authorize(model,rows,policy,actor,authorize)
    return insert_returning(session,model,prepared,policy,fields=fields)

def insert_returning_transaction(db,model,rows,policy,*,fields):
    with db.transaction() as session:return insert_returning(session,model,rows,policy,fields=fields)

def insert_returning_index(rows,field):
    rows=tuple(rows);require_unique_field(rows,field)
    return {r[field]:dict(r) for r in rows}

def insert_returning_report(rows):
    rows=tuple(rows)
    return {"count":len(rows),"fields":row_field_counts(rows)}

def insert_returning_require_count(rows,expected):
    rows=tuple(rows)
    if type(expected) is not int or expected<0 or len(rows)!=expected:raise ValueError("Insert count mismatch")
    return rows


async def insertion_async_chunks(session,model,rows,policy,*,actor,authorize,chunk_size=100):
    """Validate and authorize all rows, then insert in one rollback-safe savepoint."""
    from sqlalchemy.ext.asyncio import AsyncSession
    from .database_async_session import async_savepoint_scope
    from inspect import isawaitable
    from copy import deepcopy
    if not isinstance(session,AsyncSession) or not session.in_transaction():raise RuntimeError("Active AsyncSession transaction required")
    if type(chunk_size) is not int or not 1<=chunk_size<=1000:raise ValueError("Invalid chunk size")
    if actor is None or not callable(authorize):raise PermissionError("Insert denied")
    policy=insertion_policy(model,**policy)
    prepared=deepcopy(insertion_validate(model,rows,policy))
    for row in prepared:
        decision=authorize(actor,deepcopy(row))
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Insert denied")
    if session.new or session.dirty or session.deleted:raise RuntimeError("Flush pending changes first")
    records=[]
    async with async_savepoint_scope(session):
        for start in range(0,len(prepared),chunk_size):
            batch=[model(**row) for row in prepared[start:start+chunk_size]]
            session.add_all(batch)
            await session.flush()
            records.extend(batch)
    return tuple(records)

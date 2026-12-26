"""Select a bounded set of mapped ORM columns with deferred-load protection."""
from itertools import islice
from sqlalchemy import inspect
from sqlalchemy.orm import load_only

def selected_columns(query,names,*,maximum=128,raiseload=True):
    if type(raiseload) is not bool or type(maximum) is not int or not 1<=maximum<=1024:
        raise ValueError("Invalid column budget")
    if isinstance(names,(str,bytes)):
        raise ValueError("Expected column iterable")
    try:
        names=tuple(islice(names,maximum+1))
    except TypeError as exc:
        raise ValueError("Expected column iterable") from exc
    mapper=inspect(query.model)
    if (not 1<=len(names)<=maximum or
        any(not isinstance(name,str) or not name for name in names) or
        len(set(names))!=len(names) or not set(names)<=set(mapper.column_attrs.keys())):
        raise ValueError("Unknown, duplicate or excessive mapped columns")
    return query._new(query.statement.options(load_only(*(getattr(query.model,n) for n in names),raiseload=raiseload)))

def mapped_column_names(query):
    return tuple(inspect(query.model).column_attrs.keys())

def validate_selection(query,names):
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names) or not set(names)<=set(mapped_column_names(query)):raise ValueError("Invalid column selection")
    return tuple(names)

def select_columns(query,names):
    return selected_columns(query,validate_selection(query,names))

def exclude_columns(query,names):
    excluded=set(validate_selection(query,names))
    return select_columns(query,[n for n in mapped_column_names(query) if n not in excluded])

def unknown_columns(query,names):
    return tuple(dict.fromkeys(n for n in names if n not in mapped_column_names(query)))

def selection_report(query,names):
    selected=validate_selection(query,names)
    return {"selected":selected,"omitted":tuple(n for n in mapped_column_names(query) if n not in selected)}

def require_selected(query,names,required):
    selection=validate_selection(query,names)
    if not set(required)<=set(selection):raise ValueError("Required columns missing")
    return select_columns(query,selection)

def merge_selection(query,*groups):
    names=tuple(dict.fromkeys(n for group in groups for n in validate_selection(query,group)))
    return validate_selection(query,names)

def select_groups(query,*groups):
    return select_columns(query,merge_selection(query,*groups))

def select_allowed(query,names,allowed):
    selection=validate_selection(query,names)
    if not set(selection)<=set(validate_selection(query,allowed)):raise ValueError("Column selection outside allowlist")
    return select_columns(query,selection)

def primary_column_names(query):
    mapper=inspect(query.model)
    return tuple(mapper.get_property_by_column(c).key for c in mapper.primary_key)

def nullable_column_names(query):
    return tuple(v.key for v in inspect(query.model).column_attrs if all(getattr(c,"nullable",False) for c in v.columns))

def projection_selection(query,requested,*,allowed,required=()):
    if not isinstance(required,(list,tuple)) or len(required)>100 or len(set(required))!=len(required): raise ValueError("Invalid required columns")
    if not isinstance(requested,(list,tuple)) or len(requested)>100 or len(set(requested))!=len(requested): raise ValueError("Invalid requested columns")
    names=validate_selection(query,tuple(dict.fromkeys((*required,*requested))))
    if not set(names)<=set(validate_selection(query,allowed)): raise ValueError("Projection outside allowlist")
    return names

def projection_statement(query,names,*,limit=1000):
    names=validate_selection(query,names)
    if type(limit) is not int or not 1<=limit<=10000: raise ValueError("Invalid row limit")
    stmt=query._select().with_only_columns(*(getattr(query.model,n).label(n) for n in names),maintain_column_froms=True)
    clause=stmt._limit_clause
    value=getattr(clause,"value",None)
    if clause is not None and (type(value) is not int or value<0): raise ValueError("Expected literal limit")
    return stmt.limit(min(value,limit+1) if clause is not None else limit+1)

def projection_rows(query,names,*,limit=1000):
    rows=query.session.execute(projection_statement(query,names,limit=limit)).mappings().all()
    if len(rows)>limit: raise ValueError("Row budget exceeded")
    return [dict(row) for row in rows]

def projection_allowed_rows(query,requested,*,allowed,required=(),limit=1000):
    return projection_rows(query,projection_selection(query,requested,allowed=allowed,required=required),limit=limit)

def projection_authorized_rows(query,requested,*,allowed,required=(),actor,authorize,limit=1000):
    from .orm_tools import sync_call
    names=projection_selection(query,requested,allowed=allowed,required=required)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in names): raise PermissionError("Projection denied")
    return projection_rows(query,names,limit=limit)

def projection_require_nonnull(query,names,*,limit=1000):
    rows=projection_rows(query,names,limit=limit)
    if any(v is None for row in rows for v in row.values()): raise ValueError("Null projection value")
    return rows

def projection_keyed(query,key,names,*,limit=1000):
    names=validate_selection(query,tuple(dict.fromkeys((key,*names))))
    result={}
    for row in projection_rows(query,names,limit=limit):
        value=row[key]
        if value is None or value in result: raise ValueError("Invalid or duplicate key")
        result[value]=row
    return result

def projection_transform(query,names,callback,*,limit=1000):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError("Expected callback")
    return [sync_call(callback,row) for row in projection_rows(query,names,limit=limit)]

def public_column_names(query):
    hidden=set(getattr(query.model,"__hidden__",()))|{"password_hash","digest","secret"}
    return tuple(k for k in mapped_column_names(query) if k not in hidden)

def public_column_selection(query,names,*,required=()):
    if not isinstance(required,(list,tuple)) or not isinstance(names,(list,tuple)):raise ValueError("Invalid selection")
    return projection_selection(query,names,allowed=public_column_names(query),required=required)

def public_select_columns(query,names,*,required=()):
    return select_columns(query,public_column_selection(query,names,required=required))

def public_projection_rows(query,names,*,required=(),limit=1000):
    return projection_rows(query,public_column_selection(query,names,required=required),limit=limit)

def column_loaded_inventory(instance):
    state=inspect(instance)
    return tuple(k for k in state.mapper.column_attrs.keys() if k not in state.unloaded)

def column_unloaded_inventory(instance):
    state=inspect(instance)
    return tuple(k for k in state.mapper.column_attrs.keys() if k in state.unloaded)

def column_require_loaded(instance,names):
    if not isinstance(names,(tuple,list)) or not set(names)<=set(column_loaded_inventory(instance)):raise RuntimeError("Required column not loaded")
    return instance

def column_loaded_record(instance,names):
    state=inspect(instance);column_require_loaded(instance,names)
    hidden=set(getattr(type(instance),"__hidden__",()))|{"password_hash","digest","secret"}
    if set(names)&hidden:raise PermissionError("Hidden column denied")
    return {k:state.dict[k] for k in names}

def column_loaded_report(instance):
    return {"loaded":column_loaded_inventory(instance),"unloaded":column_unloaded_inventory(instance)}

def public_projection_authorized(query,names,*,actor,authorize,required=(),limit=1000):
    from .orm_tools import sync_call
    fields=public_column_selection(query,names,required=required)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in fields):raise PermissionError("Column denied")
    return projection_rows(query,fields,limit=limit)


async def public_projection_async_authorized(query,names,*,actor,authorize,required=(),limit=1000):
    """Authorize all public projected fields before issuing asynchronous SQL."""
    from inspect import isawaitable
    from .orm_async_query import AsyncQuery
    if not isinstance(query,AsyncQuery):raise TypeError("Expected AsyncQuery")
    if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid row limit")
    fields=public_column_selection(query,names,required=required)
    if actor is None or not callable(authorize):raise PermissionError("Column denied")
    for key in fields:
        decision=authorize(actor,key)
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Column denied")
    return await query.select_fields(*fields,maximum=limit)

from sqlalchemy import inspect
from collections.abc import Mapping
from itertools import islice

def _fields(model,fields):
    mapped=set(inspect(model).column_attrs.keys())-set(getattr(model,"__hidden__",()))-{"password_hash","digest","secret"}
    if not isinstance(fields,(tuple,list)) or not 1<=len(fields)<=64 or any(not isinstance(k,str) or k not in mapped for k in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid projection: Invalid fields")
    return tuple(fields)

def _row_limit(value):
    if type(value) is not int or not 1<=value<=10000:raise ValueError("Invalid row limit")
    return value

def project(query,*fields,max_rows=1000):
    _row_limit(max_rows)
    fields=_fields(query.model,fields)
    statement=query._select().with_only_columns(*(getattr(query.model,f).label(f) for f in fields),maintain_column_froms=True)
    existing=statement._limit_clause
    cap=max_rows+1
    if existing is not None:
        value=getattr(existing,"value",None)
        if type(value) is not int or value<0:
            raise ValueError("Expected a static query limit")
        cap=min(cap,value)
    if statement._fetch_clause is not None:
        from sqlalchemy import select
        statement=select(statement.subquery())
    result=query.session.execute(statement.limit(cap)).mappings()
    try:rows=result.all()
    finally:result.close()
    if len(rows)>max_rows: raise ValueError("Projection exceeds limit")
    return [dict(row) for row in rows]

def projection_contract(model,fields,transforms=None):
    fields=_fields(model,fields)
    transforms={} if transforms is None else transforms
    if not isinstance(transforms,dict) or not transforms.keys()<=set(fields) or any(not callable(v) for v in transforms.values()):raise ValueError("Invalid transforms")
    return {"fields":tuple(fields),"transforms":dict(transforms)}

def projection_apply(row,contract):
    from .orm_tools import sync_call
    fields=tuple(contract["fields"]);transforms=dict(contract["transforms"])
    if not isinstance(row,Mapping) or set(row)!=set(fields):raise ValueError("Unexpected projection")
    row=dict(row)
    return {k:sync_call(transforms[k],row[k]) if k in transforms else row[k] for k in fields}

def projection_contract_records(query,contract,*,maximum=1000):
    contract=projection_contract(query.model,**contract)
    return tuple(projection_apply(r,contract) for r in project(query,*contract["fields"],max_rows=maximum))

def projection_registry(model,contracts):
    if not isinstance(contracts,dict) or not 1<=len(contracts)<=100 or any(not isinstance(k,str) or not k for k in contracts):raise ValueError("Invalid registry")
    if any(not isinstance(v,dict) or "fields" not in v or not v.keys()<={"fields","transforms"} for v in contracts.values()):raise ValueError("Invalid registry contract")
    return {k:projection_contract(model,**v) for k,v in contracts.items()}

def projection_named(query,contracts,name,**options):
    return projection_contract_records(query,projection_registry(query.model,contracts)[name],**options)

def projection_authorized(query,contract,*,actor,authorize,**options):
    from .orm_tools import sync_call
    contract=projection_contract(query.model,**contract)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in contract["fields"]):raise PermissionError("Projection denied")
    return projection_contract_records(query,contract,**options)

def projection_require_unique(rows,identity,*,maximum=10000):
    _row_limit(maximum)
    if not isinstance(identity,str) or not identity or isinstance(rows,(str,bytes,Mapping)):raise ValueError("Invalid identity inventory")
    result={}
    for index,row in enumerate(islice(rows,maximum+1)):
        if index>=maximum or not isinstance(row,Mapping) or identity not in row:raise ValueError("Invalid identity inventory")
        key=row[identity]
        try:duplicate=key in result
        except TypeError:raise ValueError("Invalid identity") from None
        if key is None or duplicate:raise ValueError("Invalid identity")
        result[key]=dict(row)
    return result

def projection_contract_report(query,contract,**options):
    rows=projection_contract_records(query,contract,**options)
    return {"records":rows,"count":len(rows),"transformed_fields":tuple(contract.get("transforms",{}))}

def projection_field_changes(previous,current):
    a,b=set(previous["fields"]),set(current["fields"])
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b)),"transforms_changed":tuple(sorted(k for k in a&b if previous.get("transforms",{}).get(k) is not current.get("transforms",{}).get(k)))}

def projection_contract_select(model,contract,fields):
    row=projection_contract(model,**contract)
    if not isinstance(fields,(tuple,list)) or any(not isinstance(k,str) or k not in row["fields"] for k in fields):raise PermissionError("Field denied")
    return projection_contract(model,fields,{k:v for k,v in row["transforms"].items() if k in fields})


async def projection_async_authorized(session,query_factory,model,contract,*,actor,authorize,maximum=1000):
    """Read a scoped projection through AsyncSession after all-field authorization."""
    from sqlalchemy.ext.asyncio import AsyncSession
    from inspect import isawaitable
    if not isinstance(session,AsyncSession) or not callable(query_factory):raise TypeError("Expected async session and query factory")
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid row limit")
    contract=projection_contract(model,**contract)
    if actor is None or not callable(authorize):raise PermissionError("Projection denied")
    for field in contract["fields"]:
        allowed=authorize(actor,field)
        if isawaitable(allowed):allowed=await allowed
        if allowed is not True:raise PermissionError("Projection denied")
    def load(sync):
        query=query_factory(sync)
        if query.model is not model or query.session is not sync:raise ValueError("Query scope mismatch")
        return project(query,*contract["fields"],max_rows=maximum)
    rows=await session.run_sync(load)
    for row in rows:
        for field in contract["fields"]:
            if field not in contract["transforms"]:continue
            value=contract["transforms"][field](row[field])
            row[field]=await value if isawaitable(value) else value
    return tuple(rows)

def projection_indexed_records(query,contract,identity,*,maximum=1000):
    """Read a bounded scoped projection and index it by a required unique field."""
    contract=projection_contract(query.model,**contract)
    _row_limit(maximum)
    if identity not in contract["fields"]:raise ValueError("Identity must be projected")
    return projection_require_unique(projection_contract_records(query,contract,maximum=maximum),identity,maximum=maximum)

from sqlalchemy import inspect

def project(query,*fields,max_rows=1000):
    if type(max_rows) is not int or not 1<=max_rows<=10000:
        raise ValueError("Invalid row limit")
    mapper=inspect(query.model)
    hidden=set(getattr(query.model,"__hidden__",()))|{"password_hash","digest","secret"}
    if not 1<=len(fields)<=64 or any(not isinstance(f,str) or f not in mapper.column_attrs or f in hidden for f in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid projection")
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
    mapped=set(inspect(model).column_attrs.keys())-set(getattr(model,"__hidden__",()))-{"password_hash","digest","secret"}
    if not isinstance(fields,(tuple,list)) or not 1<=len(fields)<=64 or len(set(fields))!=len(fields) or not set(fields)<=mapped:raise ValueError("Invalid fields")
    transforms={} if transforms is None else transforms
    if not isinstance(transforms,dict) or not transforms.keys()<=set(fields) or any(not callable(v) for v in transforms.values()):raise ValueError("Invalid transforms")
    return {"fields":tuple(fields),"transforms":dict(transforms)}

def projection_apply(row,contract):
    from .orm_tools import sync_call
    if set(row)!=set(contract["fields"]):raise ValueError("Unexpected projection")
    return {k:sync_call(contract["transforms"][k],row[k]) if k in contract["transforms"] else row[k] for k in contract["fields"]}

def projection_contract_records(query,contract,*,maximum=1000):
    contract=projection_contract(query.model,**contract)
    return tuple(projection_apply(r,contract) for r in project(query,*contract["fields"],max_rows=maximum))

def projection_registry(model,contracts):
    if not isinstance(contracts,dict) or not 1<=len(contracts)<=100 or any(not isinstance(k,str) or not k for k in contracts):raise ValueError("Invalid registry")
    return {k:projection_contract(model,**v) for k,v in contracts.items()}

def projection_named(query,contracts,name,**options):
    return projection_contract_records(query,projection_registry(query.model,contracts)[name],**options)

def projection_authorized(query,contract,*,actor,authorize,**options):
    from .orm_tools import sync_call
    contract=projection_contract(query.model,**contract)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in contract["fields"]):raise PermissionError("Projection denied")
    return projection_contract_records(query,contract,**options)

def projection_require_unique(rows,identity):
    result={}
    for row in rows:
        key=row[identity]
        if key is None or key in result:raise ValueError("Invalid identity")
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
    if not isinstance(fields,(tuple,list)) or not set(fields)<=set(row["fields"]):raise PermissionError("Field denied")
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
        for field,callback in contract["transforms"].items():
            value=callback(row[field])
            row[field]=await value if isawaitable(value) else value
    return tuple(rows)

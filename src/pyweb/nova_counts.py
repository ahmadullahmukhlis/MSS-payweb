"""Aggregate counts under the same resource policy and row scope as listings."""
from fastapi import HTTPException
from sqlalchemy import select,func
from .nova_resources import AdminResources

def resource_counts(service,user,names):
    if not isinstance(service,AdminResources):raise TypeError("Resource registry required")
    if not isinstance(names,(tuple,list)) or not 1<=len(names)<=32 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names):
        raise ValueError("Invalid resource selection")
    statements=[]
    for name in names:
        resource,criteria=count_resource_scope(service,user,name)
        stmt=select(func.count(func.distinct(resource.pk))).where(*criteria)
        statements.append((name,stmt))
    with service.db.transaction() as s:
        return {name:s.scalar(stmt) for name,stmt in statements}

from .orm_tools import sync_call,predicate

def count_resource_scope(service,user,name):
    if not isinstance(service,AdminResources): raise TypeError("Resource registry required")
    resource=service.resources.get(name)
    if user is None or resource is None or sync_call(resource.authorize,user,"list") is not True:
        raise HTTPException(404,"Resource unavailable")
    try: scope=predicate(sync_call(resource.scope,user))
    except TypeError: raise HTTPException(403,"Row scope required") from None
    criteria=[scope]
    if hasattr(resource.model,"deleted_at"): criteria.append(resource.model.deleted_at.is_(None))
    return resource,tuple(criteria)

def scoped_resource_count(service,user,name):
    resource,criteria=count_resource_scope(service,user,name)
    with service.db.transaction() as s:
        return s.scalar(select(func.count(func.distinct(resource.pk))).where(*criteria))

def count_resource_field(service,user,name,field):
    resource,criteria=count_resource_scope(service,user,name)
    if not isinstance(field,str) or field not in resource.fields or sync_call(resource.authorize,user,"metric:"+field) is not True:
        raise HTTPException(404,"Metric unavailable")
    return resource,criteria,getattr(resource.model,field)

def resource_field_completeness(service,user,name,field):
    resource,criteria,column=count_resource_field(service,user,name,field)
    with service.db.transaction() as s:
        total,nonnull=s.execute(select(func.count(),func.count(column)).select_from(resource.model).where(*criteria)).one()
    return {"total":total,"non_null":nonnull,"null":total-nonnull}

def resource_distinct_field_count(service,user,name,field,*,include_null=False):
    if type(include_null) is not bool: raise ValueError("Invalid null policy")
    resource,criteria,column=count_resource_field(service,user,name,field)
    stmt=select(column).select_from(resource.model).where(*criteria).distinct()
    if not include_null: stmt=stmt.where(column.is_not(None))
    with service.db.transaction() as s:
        return s.scalar(select(func.count()).select_from(stmt.subquery()))

def resource_group_counts(service,user,name,field,*,limit=100):
    if type(limit) is not int or not 1<=limit<=100: raise ValueError("Invalid group budget")
    resource,criteria,column=count_resource_field(service,user,name,field)
    stmt=select(column,func.count()).select_from(resource.model).where(*criteria).group_by(column).order_by(column.asc().nulls_last()).limit(limit+1)
    with service.db.transaction() as s: rows=s.execute(stmt).all()
    if len(rows)>limit: raise ValueError("Group budget exceeded")
    return tuple({"value":v,"count":n} for v,n in rows)

def resource_numeric_summary(service,user,name,field):
    resource,criteria,column=count_resource_field(service,user,name,field)
    from decimal import Decimal
    try: kind=column.property.columns[0].type.python_type
    except NotImplementedError: raise ValueError("Numeric column required") from None
    if kind not in (int,float,Decimal): raise ValueError("Numeric column required")
    stmt=select(func.count(column),func.sum(column),func.avg(column),func.min(column),func.max(column)).select_from(resource.model).where(*criteria)
    with service.db.transaction() as s:
        return dict(zip(("count","sum","average","min","max"),s.execute(stmt).one()))

def resource_metric_batch(service,user,name,fields):
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=32 or any(not isinstance(f,str) for f in fields) or len(set(fields))!=len(fields): raise ValueError("Invalid fields")
    specs=[count_resource_field(service,user,name,f) for f in fields]
    resource,criteria,_=specs[0]
    # Use the same trusted row scope for every projection in this query.
    expressions=[func.count()]+[func.count(spec[2]) for spec in specs]
    with service.db.transaction() as s: values=s.execute(select(*expressions).select_from(resource.model).where(*criteria)).one()
    return {f:{"non_null":n,"null":values[0]-n} for f,n in zip(fields,values[1:],strict=True)}

def resource_count_gate(service,user,maximums):
    if not isinstance(maximums,dict) or not 1<=len(maximums)<=32 or any(type(v) is not int or v<0 for v in maximums.values()): raise ValueError("Invalid thresholds")
    counts=resource_counts(service,user,list(maximums))
    return {"counts":counts,"ready":all(counts[k]<=v for k,v in maximums.items())}

def resource_count_delta(before,after):
    if not isinstance(before,dict) or not isinstance(after,dict) or before.keys()!=after.keys() or any(type(v) is not int or v<0 for v in (*before.values(),*after.values())): raise ValueError("Invalid count scope")
    return {k:after[k]-before[k] for k in before}

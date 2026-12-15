"""Scoped administrative resource filtering with explicit field and operator policies."""
from fastapi import HTTPException
from sqlalchemy import select
from .nova_resources import AdminResources

def filtered_page(service,user,name,filters,*,allowed,after=0,limit=20):
    if not isinstance(service,AdminResources):raise TypeError("Resource registry required")
    resource=service.resources.get(name)
    if user is None or resource is None or resource.authorize(user,"list") is not True:
        raise HTTPException(404,"Resource unavailable")
    if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=100:
        raise ValueError("Invalid page")
    if not isinstance(allowed,dict) or not set(allowed)<=set(resource.fields) or any(t not in (str,int,bool,type(None)) for t in allowed.values()):
        raise ValueError("Explicit typed filter catalog required")
    if not isinstance(filters,dict) or len(filters)>16 or not set(filters)<=set(allowed):
        raise ValueError("Invalid filters")
    scope=resource.scope(user)
    if scope is None or type(scope) is bool:raise HTTPException(403,"Row scope required")
    columns=[getattr(resource.model,f) for f in resource.fields]
    stmt=select(resource.pk,*columns).where(scope,resource.pk>after)
    if hasattr(resource.model,"deleted_at"):stmt=stmt.where(resource.model.deleted_at.is_(None))
    for field,value in filters.items():
        if type(value) is not allowed[field] or (isinstance(value,str) and len(value)>256) or (type(value) is int and not -(2**63)<=value<2**63):
            raise ValueError("Invalid filter value")
        if isinstance(value,str):
            try: value.encode("utf-8")
            except UnicodeEncodeError: raise ValueError("Invalid filter encoding") from None
        attr=getattr(resource.model,field)
        stmt=stmt.where(attr.is_(None) if value is None else attr==value)
    with service.db.transaction() as s:rows=s.execute(stmt.order_by(resource.pk).limit(limit+1)).all()
    return {"data":[{"id":r[0],"fields":dict(zip(resource.fields,r[1:]))} for r in rows[:limit]],
            "next_after":rows[limit-1][0] if len(rows)>limit else None}

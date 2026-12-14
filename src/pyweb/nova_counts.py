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
        resource=service.resources.get(name)
        if user is None or resource is None or resource.authorize(user,"list") is not True:
            raise HTTPException(404,"Resource unavailable")
        scope=resource.scope(user)
        if scope is None:raise HTTPException(403,"Row scope required")
        stmt=select(func.count(func.distinct(resource.pk))).where(scope)
        if hasattr(resource.model,"deleted_at"):stmt=stmt.where(resource.model.deleted_at.is_(None))
        statements.append((name,stmt))
    with service.db.transaction() as s:
        return {name:s.scalar(stmt) for name,stmt in statements}

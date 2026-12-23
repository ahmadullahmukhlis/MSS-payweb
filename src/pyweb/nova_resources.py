"""Read-only administrative resource registry with explicit row and column access."""
from dataclasses import dataclass
import re
from fastapi import APIRouter,Depends,HTTPException,Query,Response
from sqlalchemy import inspect,select
from .database import Model

@dataclass(frozen=True)
class Resource:
    model:type
    fields:tuple
    scope:object
    authorize:object
    def __post_init__(self):
        if not isinstance(self.model,type) or not issubclass(self.model,Model):
            raise TypeError("Expected mapped framework model")
        mapper=inspect(self.model)
        if len(mapper.primary_key)!=1 or mapper.primary_key[0].type.python_type is not int:
            raise ValueError("Integer primary key required")
        hidden=set(getattr(self.model,"__hidden__",()))|{"password_hash","digest","secret"}
        if not isinstance(self.fields,tuple) or not 1<=len(self.fields)<=32 or len(set(self.fields))!=len(self.fields) or not set(self.fields)<=set(mapper.column_attrs.keys())-hidden:
            raise ValueError("Explicit nonsecret fields required")
        if not callable(self.scope) or not callable(self.authorize):raise TypeError("Explicit row scope and policy required")
    @property
    def pk(self):return getattr(self.model,inspect(self.model).get_property_by_column(inspect(self.model).primary_key[0]).key)

class AdminResources:
    def __init__(self,db,resources):
        self.db,self.resources=db,dict(resources)
        if not 1<=len(self.resources)<=100 or any(not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}",name) or not isinstance(resource,Resource) for name,resource in self.resources.items()):
            raise ValueError("Invalid resource registry")
    def list_resources(self,user):
        if user is None:raise HTTPException(401,'Authentication required')
        return [{"name":name,"fields":list(resource.fields)} for name,resource in sorted(self.resources.items()) if resource.authorize(user,"list") is True]
    def page(self,user,name,*,after=0,limit=20):
        if user is None:raise HTTPException(401,'Authentication required')
        resource=self.resources.get(name)
        if resource is None or resource.authorize(user,"list") is not True:raise HTTPException(404,"Resource unavailable")
        if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid page")
        predicate=resource.scope(user)
        if predicate is None or type(predicate) is bool:raise HTTPException(403,"Row scope required")
        columns=[getattr(resource.model,f) for f in resource.fields]
        stmt=select(resource.pk,*columns).where(predicate,resource.pk>after)
        if hasattr(resource.model,"deleted_at"):stmt=stmt.where(resource.model.deleted_at.is_(None))
        with self.db.transaction() as s:
            rows=s.execute(stmt.order_by(resource.pk).limit(limit+1)).all()
        return {"data":[{"id":row[0],"fields":dict(zip(resource.fields,row[1:]))} for row in rows[:limit]],
                "next_after":rows[limit-1][0] if len(rows)>limit else None}

    def detail(self,user,name,identity):
        if user is None:raise HTTPException(401,"Authentication required")
        resource=self.resources.get(name)
        if resource is None or resource.authorize(user,"list") is not True or resource.authorize(user,"view") is not True:
            raise HTTPException(404,"Resource unavailable")
        if type(identity) is not int or not 1<=identity<2**63:raise ValueError("Invalid resource identity")
        scope=resource.scope(user)
        if scope is None or type(scope) is bool:raise HTTPException(403,"Row scope required")
        stmt=select(resource.pk,*[getattr(resource.model,f) for f in resource.fields]).where(scope,resource.pk==identity)
        if hasattr(resource.model,"deleted_at"):stmt=stmt.where(resource.model.deleted_at.is_(None))
        with self.db.transaction() as s:
            row=s.execute(stmt).first()
        if row is None:raise HTTPException(404,"Resource unavailable")
        return {"id":row[0],"fields":dict(zip(resource.fields,row[1:]))}

def admin_router(service,current_user):
    router=APIRouter(prefix="/admin/resources")
    @router.get("")
    def inventory(response:Response,user=Depends(current_user)):
        response.headers["Cache-Control"]="no-store"
        return service.list_resources(user)
    @router.get("/{name}")
    def listing(name:str,response:Response,after:int=Query(0,ge=0,lt=2**63),limit:int=Query(20,ge=1,le=100),user=Depends(current_user)):
        response.headers["Cache-Control"]="no-store"
        return service.page(user,name,after=after,limit=limit)
    @router.get("/{name}/{identity}")
    def detail(name:str,identity:int,response:Response,user=Depends(current_user)):
        response.headers["Cache-Control"]="no-store"
        if not 1<=identity<2**63:raise HTTPException(422,"Invalid resource identity")
        return service.detail(user,name,identity)
    return router

def authorized_resource(service,user,name,operation='list'):
    if user is None:raise HTTPException(401,'Authentication required')
    resource=service.resources.get(name)
    if resource is None or resource.authorize(user,'list') is not True or resource.authorize(user,operation) is not True:raise HTTPException(404,'Resource unavailable')
    return resource

def resource_fields(resource,fields=None):
    if fields is None:return resource.fields
    if isinstance(fields,str):raise ValueError('Expected fields')
    fields=tuple(fields)
    if not fields or len(set(fields))!=len(fields) or not set(fields)<=set(resource.fields):raise ValueError('Invalid projection')
    return fields

def resource_predicates(resource,user):
    predicate=resource.scope(user)
    if predicate is None or type(predicate) is bool:raise HTTPException(403,'Row scope required')
    return (predicate,resource.model.deleted_at.is_(None)) if hasattr(resource.model,'deleted_at') else (predicate,)

def resource_projection_statement(resource,user,fields=None):
    fields=resource_fields(resource,fields)
    return select(resource.pk,*[getattr(resource.model,f) for f in fields]).where(*resource_predicates(resource,user))

def resource_count(service,user,name):
    from sqlalchemy import func
    resource=authorized_resource(service,user,name)
    with service.db.transaction() as s:return s.scalar(select(func.count()).select_from(resource.model).where(*resource_predicates(resource,user)))

def resource_project_page(service,user,name,*,fields=None,after=0,limit=20):
    resource=authorized_resource(service,user,name);fields=resource_fields(resource,fields)
    if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=100:raise ValueError('Invalid page')
    stmt=resource_projection_statement(resource,user,fields).where(resource.pk>after).order_by(resource.pk).limit(limit+1)
    with service.db.transaction() as s:rows=s.execute(stmt).all()
    return {'data':[{'id':r[0],'fields':dict(zip(fields,r[1:]))} for r in rows[:limit]],'next_after':rows[limit-1][0] if len(rows)>limit else None}

def resource_identity_selection(identities,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=500:raise ValueError('Invalid maximum')
    rows=tuple(islice(identities,maximum+1))
    if len(rows)>maximum or any(type(v) is not int or not 1<=v<2**63 for v in rows):raise ValueError('Invalid identities')
    return tuple(dict.fromkeys(rows))

def resource_project_many(service,user,name,identities,*,fields=None,maximum=100):
    resource=authorized_resource(service,user,name,'view');fields=resource_fields(resource,fields);ids=resource_identity_selection(identities,maximum=maximum)
    if not ids:return []
    with service.db.transaction() as s:rows=s.execute(resource_projection_statement(resource,user,fields).where(resource.pk.in_(ids))).all()
    by={r[0]:{'id':r[0],'fields':dict(zip(fields,r[1:]))} for r in rows}
    return [by[i] for i in ids if i in by]

def resource_require_many(service,user,name,identities,*,fields=None,maximum=100):
    ids=resource_identity_selection(identities,maximum=maximum);rows=resource_project_many(service,user,name,ids,fields=fields,maximum=maximum)
    if len(ids)!=len(rows):raise HTTPException(404,'Record unavailable')
    return rows

def resource_inventory_counts(service,user):
    return [{**row,'count':resource_count(service,user,row['name'])} for row in service.list_resources(user)]

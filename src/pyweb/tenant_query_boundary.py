from sqlalchemy import inspect

class TenantAccess:
    def __init__(self,session,model,tenant,*,column="tenant_id"):
        mapper=inspect(model)
        if column not in mapper.column_attrs or tenant is None:raise ValueError("Invalid tenant boundary")
        self.session,self.model,self.tenant,self.column=session,model,tenant,column
        self.attribute=getattr(model,column)
    def query(self):
        return self.model.query(self.session).filter(self.attribute==self.tenant)
    def create(self,**values):
        if self.column in values and values[self.column]!=self.tenant:raise PermissionError("Tenant mismatch")
        return self.model.create(self.session,**{**values,self.column:self.tenant})
    def find(self,identity):
        keys=inspect(self.model).primary_key
        if len(keys)!=1:raise ValueError("Single primary key required")
        return self.query().filter(keys[0]==identity).first()

def tenant_identity_columns(access,identity):
    keys=tuple(inspect(access.model).primary_key)
    values=identity if isinstance(identity,tuple) else (identity,)
    if len(keys)!=len(values) or any(v is None for v in values): raise ValueError("Invalid identity")
    return tuple(zip(keys,values))

def tenant_find(access,identity):
    return access.query().filter(*(column==value for column,value in tenant_identity_columns(access,identity))).first()

def tenant_require(access,identity):
    row=tenant_find(access,identity)
    if row is None: raise LookupError("Record unavailable")
    return row

def tenant_find_many(access,identities,*,maximum=100):
    from sqlalchemy import and_,or_
    if type(maximum) is not int or not 1<=maximum<=500 or not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=maximum: raise ValueError("Invalid identity selection")
    predicates=[and_(*(k==v for k,v in tenant_identity_columns(access,i))) for i in identities]
    return access.query().filter(or_(*predicates)).get()

def tenant_validate_patch(access,values,*,allowed):
    if not isinstance(values,dict) or not isinstance(allowed,(list,tuple)) or not 1<=len(allowed)<=100 or any(not isinstance(k,str) for k in allowed) or len(set(allowed))!=len(allowed): raise ValueError("Invalid patch")
    mapper=inspect(access.model)
    keys={p.key for p in mapper.column_attrs if len(p.columns)==1 and not p.columns[0].primary_key and p.key!=access.column}
    if not set(allowed)<=keys or not values.keys()<=set(allowed): raise PermissionError("Field mutation denied")
    for k,v in values.items():
        if v is None and not mapper.column_attrs[k].columns[0].nullable: raise ValueError("Null value denied")
    return dict(values)

def tenant_patch(access,identity,values,*,allowed):
    from sqlalchemy import update
    if not access.session.in_transaction(): raise RuntimeError("Transaction required")
    patch=tenant_validate_patch(access,values,allowed=allowed)
    if not patch: return tenant_require(access,identity)
    # Preserve the scoped identity predicate even if a row changes between read and write.
    row=tenant_require(access,identity)
    scope=access.query()._select().with_only_columns(*(k for k,v in tenant_identity_columns(access,identity)),maintain_column_froms=True).where(*(k==v for k,v in tenant_identity_columns(access,identity))).exists()
    stmt=update(access.model).where(access.attribute==access.tenant,*(k==v for k,v in tenant_identity_columns(access,identity)),scope.correlate(None)).values(**patch)
    if access.session.execute(stmt).rowcount!=1: raise LookupError("Record unavailable")
    access.session.refresh(row)
    return row

def tenant_patch_authorized(access,identity,values,*,allowed,actor,authorize):
    from .orm_tools import sync_call
    patch=tenant_validate_patch(access,values,allowed=allowed)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k,v) is not True for k,v in patch.items()): raise PermissionError("Field mutation denied")
    return tenant_patch(access,identity,patch,allowed=allowed)

def tenant_create_checked(access,values,*,allowed):
    if not isinstance(values,dict): raise ValueError("Expected values")
    patch=tenant_validate_patch(access,values,allowed=allowed)
    return access.create(**patch)

def tenant_exists(access,identity):
    return access.query().filter(*(k==v for k,v in tenant_identity_columns(access,identity))).exists()

def tenant_project(access,identity,fields):
    from copy import deepcopy
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=100 or len(set(fields))!=len(fields) or any(not isinstance(k,str) or k not in inspect(access.model).column_attrs or k in set(getattr(access.model,"__hidden__",())) for k in fields): raise ValueError("Invalid projection")
    row=tenant_require(access,identity)
    return {k:deepcopy(getattr(row,k)) for k in fields}

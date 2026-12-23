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

def tenant_primary_key(access):
    keys=inspect(access.model).primary_key
    if len(keys)!=1: raise ValueError('Single primary key required')
    return keys[0]

def tenant_find_many(access,identities,*,limit=1000):
    ids=tuple(dict.fromkeys(identities))
    if type(limit) is not int or not 1<=limit<=1000 or len(ids)>limit or None in ids: raise ValueError('Invalid identities')
    if not ids: return []
    return access.query().filter(tenant_primary_key(access).in_(ids)).get()

def tenant_require_record(access,identity):
    record=access.find(identity)
    if record is None: raise LookupError('Record unavailable')
    return record

def tenant_page(access,*,after=None,size=50):
    if type(size) is not int or not 1<=size<=500: raise ValueError('Invalid page size')
    key=tenant_primary_key(access)
    q=access.query()
    if after is not None: q=q.filter(key>after)
    rows=q._new(q.statement.order_by(key).limit(size+1)).get()
    return rows[:size],len(rows)>size

def tenant_allowed_values(access,values,*,allowed):
    mapper=inspect(access.model)
    protected={access.column,'deleted_at','password_hash','digest','secret'}|set(getattr(access.model,'__hidden__',()))|{mapper.get_property_by_column(c).key for c in mapper.primary_key}
    if not isinstance(values,dict) or not values or not set(values)<=set(allowed) or not set(values)<=set(mapper.column_attrs.keys())-protected: raise ValueError('Invalid mutation fields')
    return dict(values)

def tenant_update(access,identity,values,*,allowed):
    data=tenant_allowed_values(access,values,allowed=allowed)
    record=tenant_require_record(access,identity)
    for field,value in data.items(): setattr(record,field,value)
    access.session.flush()
    return record

def tenant_compare_update(access,identity,expected,values,*,allowed):
    from sqlalchemy import update
    if not isinstance(expected,dict) or not expected: raise ValueError('Expected comparison fields')
    comparison=tenant_allowed_values(access,expected,allowed=allowed)
    data=tenant_allowed_values(access,values,allowed=allowed)
    key=tenant_primary_key(access)
    scoped=access.query().filter(key==identity)._select().with_only_columns(key,maintain_column_froms=True)
    stmt=update(access.model).where(key.in_(scoped),*(getattr(access.model,k)==v for k,v in comparison.items())).values(**data)
    return access.session.execute(stmt).rowcount==1

def tenant_update_batch(access,changes,*,allowed,limit=100):
    if not isinstance(changes,dict) or type(limit) is not int or not 1<=limit<=500 or len(changes)>limit: raise ValueError('Invalid batch')
    with access.session.begin_nested():
        return [tenant_update(access,i,v,allowed=allowed) for i,v in changes.items()]

def tenant_project(access,identity,fields):
    record=tenant_require_record(access,identity)
    if isinstance(fields,str): raise ValueError('Expected field list')
    return record.to_dict(include=tuple(fields))

def tenant_count(access):
    from sqlalchemy import select,func
    scope=access.query()._select().order_by(None).subquery()
    return access.session.scalar(select(func.count()).select_from(scope))

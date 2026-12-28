from collections.abc import Mapping
from dataclasses import dataclass

@dataclass(frozen=True)
class CompositeIdentity:
    fields: tuple
    def __post_init__(self):
        if not isinstance(self.fields,tuple) or not self.fields or any(not isinstance(f,str) or not f.isidentifier() for f in self.fields) or len(set(self.fields))!=len(self.fields):
            raise ValueError("Invalid identity fields")
    def key(self,attributes):
        if not isinstance(attributes,Mapping) or any(f not in attributes or attributes[f] is None for f in self.fields):
            raise ValueError("Missing identity")
        key=tuple(attributes[f] for f in self.fields)
        hash(key)
        return key
    def filters(self,attributes):
        return dict(zip(self.fields,self.key(attributes)))


def identity_from_key(identity,key):
    if not isinstance(key,(tuple,list)) or len(key)!=len(identity.fields): raise ValueError('Invalid identity key')
    row=dict(zip(identity.fields,key,strict=True));identity.key(row)
    return row


def identity_matches(identity,left,right):
    return identity.key(left)==identity.key(right)


def identity_index(identity,rows,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid budget')
    rows=tuple(islice(rows,maximum+1));result={}
    if len(rows)>maximum: raise ValueError('Row budget exceeded')
    for row in rows:
        key=identity.key(row)
        if key in result: raise ValueError('Duplicate identity')
        result[key]=dict(row)
    return result


def identity_difference(identity,before,after):
    a,b=(identity_index(identity,rows) for rows in (before,after))
    return {'added':tuple(k for k in b if k not in a),'removed':tuple(k for k in a if k not in b),'changed':tuple(k for k in a if k in b and a[k]!=b[k])}


def identity_expression(identity,columns,attributes):
    from sqlalchemy import and_
    row=identity.filters(attributes)
    if not set(row)<=set(columns.keys()): raise ValueError('Unknown identity column')
    return and_(*(columns[k]==v for k,v in row.items()))


def identity_filter_query(identity,statement,columns,attributes):
    return statement.where(identity_expression(identity,columns,attributes))


def identity_filter_batch(identity,statement,columns,rows,*,maximum=100):
    from sqlalchemy import or_,false
    index=identity_index(identity,rows,maximum=maximum)
    return statement.where(or_(*(identity_expression(identity,columns,v) for v in index.values())) if index else false())


def identity_for_model(model):
    from sqlalchemy import inspect
    mapper=inspect(model)
    return CompositeIdentity(tuple(mapper.get_property_by_column(c).key for c in mapper.primary_key))


def identity_model_key(model):
    identity=identity_for_model(type(model))
    return identity.key({k:getattr(model,k) for k in identity.fields})


def identity_find(session,model,attributes):
    identity=identity_for_model(model);key=identity.key(attributes)
    return session.get(model,key[0] if len(key)==1 else key)

def identity_model_columns(model):
    from sqlalchemy import inspect
    mapper=inspect(model)
    identity=identity_for_model(model)
    return identity,{key:getattr(model,key) for key in identity.fields},frozenset(mapper.column_attrs.keys())

def identity_update_values(model,values,*,allowed):
    identity,_,columns=identity_model_columns(model)
    if not isinstance(allowed,(list,tuple,set,frozenset)) or not set(allowed)<=columns-set(identity.fields) or not isinstance(values,dict) or not values or not values.keys()<=set(allowed):raise ValueError("Invalid mutable fields")
    return dict(values)

def identity_select_one(session,model,attributes,*,predicates=()):
    from sqlalchemy import select
    identity,columns,_=identity_model_columns(model)
    return session.execute(identity_filter_query(identity,select(model).where(*predicates),columns,attributes)).scalar_one_or_none()

def identity_require_one(session,model,attributes,*,predicates=()):
    row=identity_select_one(session,model,attributes,predicates=predicates)
    if row is None:raise LookupError("Record missing")
    return row

def identity_update_one(session,model,attributes,values,*,allowed,predicates=()):
    from sqlalchemy import update
    identity,columns,_=identity_model_columns(model)
    values=identity_update_values(model,values,allowed=allowed)
    return session.execute(identity_filter_query(identity,update(model).where(*predicates),columns,attributes).values(**values)).rowcount==1

def identity_delete_one(session,model,attributes,*,predicates=()):
    from sqlalchemy import delete
    identity,columns,_=identity_model_columns(model)
    return session.execute(identity_filter_query(identity,delete(model).where(*predicates),columns,attributes)).rowcount==1

def identity_update_batch(session,model,entries,*,allowed,maximum=100,predicates=()):
    from itertools import islice
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid limit")
    identity,_,_=identity_model_columns(model)
    rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum:raise ValueError("Batch limit exceeded")
    prepared=[];seen=set()
    for attributes,values in rows:
        key=identity.key(attributes)
        if key in seen:raise ValueError("Duplicate identity")
        seen.add(key);prepared.append((identity.filters(attributes),identity_update_values(model,values,allowed=allowed)))
    with session.begin_nested():
        for attributes,values in prepared:
            if not identity_update_one(session,model,attributes,values,allowed=allowed,predicates=predicates):raise LookupError("Record missing or out of scope")
    return len(prepared)

def identity_authorized_update(session,model,attributes,values,*,actor,authorize,allowed,predicates=()):
    from .orm_tools import sync_call
    from copy import deepcopy
    identity,_,_=identity_model_columns(model)
    key=deepcopy(identity.filters(attributes));values=deepcopy(identity_update_values(model,values,allowed=allowed))
    if actor is None or not callable(authorize) or sync_call(authorize,actor,deepcopy(key),deepcopy(values)) is not True:raise PermissionError("Update denied")
    return identity_update_one(session,model,key,values,allowed=allowed,predicates=predicates)

def identity_select_many(session,model,attributes,*,maximum=100,predicates=()):
    from sqlalchemy import select
    identity,columns,_=identity_model_columns(model)
    statement=identity_filter_batch(identity,select(model).where(*predicates),columns,attributes,maximum=maximum)
    return {identity_model_key(row):row for row in session.scalars(statement).unique()}

def identity_require_many(session,model,attributes,*,maximum=100,predicates=()):
    identity,_,_=identity_model_columns(model)
    expected=identity_index(identity,attributes,maximum=maximum)
    rows=identity_select_many(session,model,expected.values(),maximum=maximum,predicates=predicates)
    if rows.keys()!=expected.keys():raise LookupError("Record inventory incomplete")
    return rows


def identity_authorized_batch(session,model,entries,*,actor,authorize,allowed,maximum=100,predicates=()):
    """Authorize every bounded write before applying the transactional batch."""
    from itertools import islice
    from copy import deepcopy
    from .orm_tools import sync_call
    if actor is None or not callable(authorize):raise PermissionError("Update denied")
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid limit")
    identity,_,_=identity_model_columns(model)
    rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum:raise ValueError("Batch limit exceeded")
    prepared=[]
    seen=set()
    for attrs,values in rows:
        key=identity.key(attrs)
        if key in seen:raise ValueError("Duplicate identity")
        seen.add(key)
        prepared.append((deepcopy(identity.filters(attrs)),deepcopy(identity_update_values(model,values,allowed=allowed))))
    for attrs,values in prepared:
        if sync_call(authorize,actor,deepcopy(attrs),deepcopy(values)) is not True:
            raise PermissionError("Update denied")
    return identity_update_batch(session,model,prepared,allowed=allowed,maximum=maximum,predicates=predicates)

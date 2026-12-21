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
    if not set(row)<=columns.keys(): raise ValueError('Unknown identity column')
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

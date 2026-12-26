from sqlalchemy import inspect,select

def require_record(query,identity):
    mapper=inspect(query.model)
    values=identity if isinstance(identity,tuple) else (identity,)
    keys=mapper.primary_key
    if len(values)!=len(keys) or any(v is None for v in values):raise ValueError("Invalid primary key")
    stmt=query._select()
    if stmt._limit_clause is None and stmt._offset_clause is None:
        record=query.filter(*(column==value for column,value in zip(keys,values))).first()
    else:
        scoped=stmt.with_only_columns(*(key.label("scope_pk_"+str(i)) for i,key in enumerate(keys)),maintain_column_froms=True).subquery()
        member=select(1).select_from(scoped).where(*(scoped.c["scope_pk_"+str(i)]==v for i,v in enumerate(values))).exists()
        record=query.session.scalars(select(query.model).where(member,*(key==v for key,v in zip(keys,values)))).first()
    if record is None:raise LookupError("Record unavailable")
    return record

def scope_identity(query,identity):
    keys=inspect(query.model).primary_key
    values=identity if isinstance(identity,tuple) else (identity,)
    if len(values)!=len(keys) or None in values: raise ValueError('Invalid identity')
    return values

def scope_identity_set(query,identities,*,limit=500):
    if type(limit) is not int or not 1<=limit<=500: raise ValueError('Invalid limit')
    from itertools import islice
    values=list(islice(identities,limit+1))
    if len(values)>limit: raise ValueError('Identity budget exceeded')
    return tuple(dict.fromkeys(scope_identity(query,v) for v in values))

def scope_key_select(query):
    keys=inspect(query.model).primary_key
    stmt=query._select()
    if stmt._limit_clause is None and stmt._offset_clause is None: stmt=stmt.order_by(None)
    return stmt.with_only_columns(*keys,maintain_column_froms=True)

def scope_lookup_many(query,identities,*,limit=500):
    from sqlalchemy import tuple_
    values=scope_identity_set(query,identities,limit=limit)
    if not values: return {}
    keys=inspect(query.model).primary_key
    predicate=tuple_(*keys) if len(keys)>1 else keys[0]
    requested=values if len(keys)>1 else [v[0] for v in values]
    stmt=select(query.model).where(predicate.in_(scope_key_select(query)),predicate.in_(requested))
    mapper=inspect(query.model)
    return {tuple(getattr(row,mapper.get_property_by_column(c).key) for c in keys):row for row in query.session.scalars(stmt).unique()}

def scope_find_ordered(query,identities,*,limit=500):
    ids=scope_identity_set(query,identities,limit=limit)
    found=scope_lookup_many(query,ids,limit=limit)
    return [found[i] for i in ids if i in found]

def scope_require_many(query,identities,*,limit=500):
    ids=scope_identity_set(query,identities,limit=limit)
    found=scope_lookup_many(query,ids,limit=limit)
    if len(found)!=len(ids): raise LookupError('Records unavailable')
    return [found[i] for i in ids]

def scope_missing(query,identities,*,limit=500):
    ids=scope_identity_set(query,identities,limit=limit)
    found=scope_lookup_many(query,ids,limit=limit)
    return [i for i in ids if i not in found]

def scope_contains_all(query,identities,*,limit=500):
    return not scope_missing(query,identities,limit=limit)

def scope_contains_any(query,identities,*,limit=500):
    return bool(scope_lookup_many(query,identities,limit=limit))

def scope_project_many(query,identities,fields,*,limit=500):
    from itertools import islice
    if isinstance(fields,(str,bytes)): raise ValueError('Expected field list')
    fields=tuple(islice(fields,65))
    hidden=set(getattr(query.model,'__hidden__',()))|{'password_hash','digest','secret'}
    mapped=set(inspect(query.model).column_attrs.keys())-hidden
    if not 1<=len(fields)<=64 or any(not isinstance(k,str) or k not in mapped for k in fields) or len(set(fields))!=len(fields):raise ValueError('Invalid projection fields')
    return [r.to_dict(include=fields) for r in scope_require_many(query,identities,limit=limit)]

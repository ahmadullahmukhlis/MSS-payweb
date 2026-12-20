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

from sqlalchemy import inspect
def require_record(query,identity):
    mapper=inspect(query.model)
    values=identity if isinstance(identity,tuple) else (identity,)
    if len(values)!=len(mapper.primary_key):raise ValueError("Invalid primary key")
    scoped=query.filter(*(column==value for column,value in zip(mapper.primary_key,values)))
    record=scoped.first()
    if record is None:raise LookupError("Record unavailable")
    return record

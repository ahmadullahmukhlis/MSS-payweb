from sqlalchemy import inspect

def project(query,*fields,max_rows=1000):
    if type(max_rows) is not int or not 1<=max_rows<=10000:raise ValueError("Invalid row limit")
    mapper=inspect(query.model)
    hidden=set(getattr(query.model,"__hidden__",()))|{"password_hash","digest","secret"}
    if not fields or len(set(fields))!=len(fields) or any(f not in mapper.column_attrs or f in hidden for f in fields):raise ValueError("Invalid projection")
    statement=query._select().with_only_columns(*(getattr(query.model,f) for f in fields),maintain_column_froms=True)
    rows=query.session.execute(statement.limit(max_rows+1)).mappings().all()
    if len(rows)>max_rows:raise ValueError("Projection exceeds limit")
    return [dict(row) for row in rows]

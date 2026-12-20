from sqlalchemy import inspect

def project(query,*fields,max_rows=1000):
    if type(max_rows) is not int or not 1<=max_rows<=10000:
        raise ValueError("Invalid row limit")
    mapper=inspect(query.model)
    hidden=set(getattr(query.model,"__hidden__",()))|{"password_hash","digest","secret"}
    if not 1<=len(fields)<=64 or any(not isinstance(f,str) or f not in mapper.column_attrs or f in hidden for f in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid projection")
    statement=query._select().with_only_columns(*(getattr(query.model,f).label(f) for f in fields),maintain_column_froms=True)
    existing=statement._limit_clause
    cap=max_rows+1
    if existing is not None:
        value=getattr(existing,"value",None)
        if type(value) is not int or value<0:
            raise ValueError("Expected a static query limit")
        cap=min(cap,value)
    rows=query.session.execute(statement.limit(cap)).mappings().all()
    if len(rows)>max_rows: raise ValueError("Projection exceeds limit")
    return [dict(row) for row in rows]

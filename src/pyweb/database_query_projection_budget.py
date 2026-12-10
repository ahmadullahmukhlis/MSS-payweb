from sqlalchemy import inspect
def project(query,columns,*,max_rows=1000):
    names=tuple(columns)
    if type(max_rows) is not int or not 1<=max_rows<=10000 or not names or len(set(names))!=len(names) or not set(names)<=set(inspect(query.model).column_attrs.keys()):raise ValueError("Invalid projection")
    stmt=query._select().with_only_columns(*(getattr(query.model,n) for n in names)).limit(max_rows+1)
    rows=list(query.session.execute(stmt))
    if len(rows)>max_rows:raise ValueError("Projection exceeds row budget")
    return [dict(zip(names,row)) for row in rows]

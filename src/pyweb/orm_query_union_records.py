from sqlalchemy import union,union_all,inspect,select

def union_records(left,right,*fields,distinct=True,max_rows=1000):
    if left.model is not right.model or left.session is not right.session:raise ValueError("Query context mismatch")
    if type(max_rows) is not int or not 1<=max_rows<=10000 or type(distinct) is not bool:raise ValueError("Invalid limit")
    hidden=set(getattr(left.model,"__hidden__",()))|{"password_hash","digest","secret"}
    mapped=inspect(left.model).column_attrs
    if not 1<=len(fields)<=100 or any(not isinstance(f,str) or f not in mapped or f in hidden for f in fields) or len(set(fields))!=len(fields):raise ValueError("Invalid field")
    columns=[getattr(left.model,f).label(f) for f in fields]
    statements=[]
    for q in (left,right):
        stmt=q._select().with_only_columns(*columns,maintain_column_froms=True)
        if stmt._limit_clause is None and stmt._offset_clause is None:stmt=stmt.order_by(None)
        sub=stmt.subquery()
        statements.append(select(*(sub.c[f] for f in fields)))
    stmt=(union if distinct else union_all)(*statements).limit(max_rows+1)
    rows=left.session.execute(stmt).mappings().all()
    if len(rows)>max_rows:raise ValueError("Result exceeds limit")
    return [dict(row) for row in rows]

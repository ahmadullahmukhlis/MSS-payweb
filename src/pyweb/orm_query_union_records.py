from sqlalchemy import union,union_all,inspect

def union_records(left,right,*fields,distinct=True,max_rows=1000):
    if left.model is not right.model or left.session is not right.session:raise ValueError("Query context mismatch")
    if type(max_rows) is not int or not 1<=max_rows<=10000:raise ValueError("Invalid limit")
    hidden=set(getattr(left.model,"__hidden__",()))|{"password_hash","digest","secret"}
    if not fields or any(f not in inspect(left.model).column_attrs or f in hidden for f in fields):raise ValueError("Invalid field")
    columns=[getattr(left.model,f) for f in fields]
    statements=[q._select().with_only_columns(*columns,maintain_column_froms=True).order_by(None) for q in (left,right)]
    stmt=(union if distinct else union_all)(*statements).limit(max_rows+1)
    rows=left.session.execute(stmt).mappings().all()
    if len(rows)>max_rows:raise ValueError("Result exceeds limit")
    return [dict(row) for row in rows]

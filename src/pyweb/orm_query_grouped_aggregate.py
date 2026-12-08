from sqlalchemy import inspect,func,select

def grouped_count(query,field,*,max_groups=1000):
    if type(max_groups) is not int or not 1<=max_groups<=10000:raise ValueError("Invalid limit")
    if field not in inspect(query.model).column_attrs or field in set(getattr(query.model,"__hidden__",()))|{"password_hash","digest","secret"}:raise ValueError("Invalid grouping field")
    sub=query._select().order_by(None).subquery()
    column=sub.c[getattr(query.model,field).property.columns[0].key]
    stmt=select(column,func.count().label("count")).group_by(column).limit(max_groups+1)
    rows=query.session.execute(stmt).all()
    if len(rows)>max_groups:raise ValueError("Too many groups")
    return [{"value":value,"count":count} for value,count in rows]

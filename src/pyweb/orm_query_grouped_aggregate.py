from sqlalchemy import inspect,func,select

def grouped_count(query,field,*,max_groups=1000):
    if type(max_groups) is not int or not 1<=max_groups<=10000: raise ValueError("Invalid limit")
    if not isinstance(field,str) or field not in inspect(query.model).column_attrs or field in set(getattr(query.model,"__hidden__",()))|{"password_hash","digest","secret"}: raise ValueError("Invalid grouping field")
    scoped=query._select().with_only_columns(getattr(query.model,field).label("group_value"),maintain_column_froms=True)
    if scoped._limit_clause is None and scoped._offset_clause is None: scoped=scoped.order_by(None)
    sub=scoped.subquery()
    stmt=select(sub.c.group_value,func.count().label("count")).group_by(sub.c.group_value).limit(max_groups+1)
    rows=query.session.execute(stmt).all()
    if len(rows)>max_groups: raise ValueError("Too many groups")
    return [{"value":value,"count":count} for value,count in rows]

from sqlalchemy import inspect,func,select
def grouped_summary(query,group,amount,*,limit=100,include_non_null=False):
    columns=inspect(query.model).column_attrs
    if not isinstance(group,str) or not isinstance(amount,str) or group not in columns or amount not in columns or type(limit) is not int or not 1<=limit<=1000 or type(include_non_null) is not bool:raise ValueError("Invalid aggregation")
    stmt=query._select().with_only_columns(getattr(query.model,group).label("group_value"),getattr(query.model,amount).label("amount_value"),maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None:stmt=stmt.order_by(None)
    base=stmt.subquery()
    fields=[base.c.group_value,func.count(),func.sum(base.c.amount_value)]
    if include_non_null:fields.append(func.count(base.c.amount_value))
    statement=select(*fields).group_by(base.c.group_value).order_by(base.c.group_value).limit(limit+1)
    rows=list(query.session.execute(statement))
    if len(rows)>limit:raise ValueError("Group budget exceeded")
    names=["group","count","sum"]+(["non_null"] if include_non_null else [])
    return [dict(zip(names,row)) for row in rows]

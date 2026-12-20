from sqlalchemy import inspect,func,select

def summarize(query,column,*,include_average=False,include_null_count=False):
    if not isinstance(column,str) or column not in inspect(query.model).column_attrs:raise ValueError("Unknown column")
    if type(include_average) is not bool or type(include_null_count) is not bool:raise ValueError("Invalid summary policy")
    stmt=query._select().with_only_columns(getattr(query.model,column).label("value"),maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None:stmt=stmt.order_by(None)
    sub=stmt.subquery()
    fields=[func.count(),func.count(sub.c.value),func.min(sub.c.value),func.max(sub.c.value),func.sum(sub.c.value)]
    names=["rows","non_null","min","max","sum"]
    if include_average:fields.append(func.avg(sub.c.value));names.append("average")
    if include_null_count:fields.append(func.count()-func.count(sub.c.value));names.append("null_count")
    return dict(zip(names,query.session.execute(select(*fields)).one()))

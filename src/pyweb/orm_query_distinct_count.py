from sqlalchemy import inspect,select,func

def distinct_count(query,field,*,include_null=False):
    if not isinstance(field,str) or field not in inspect(query.model).column_attrs:raise ValueError("Unknown field")
    if type(include_null) is not bool:raise ValueError("Invalid null policy")
    stmt=query._select().with_only_columns(getattr(query.model,field),maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None:stmt=stmt.order_by(None)
    sub=stmt.subquery()
    column=list(sub.c)[0]
    selected=select(column).distinct()
    if not include_null:selected=selected.where(column.is_not(None))
    return query.session.scalar(select(func.count()).select_from(selected.subquery()))


def distinct_count_by(query,fields,*,include_null=False):
    if not isinstance(fields,(list,tuple)) or not 1<=len(fields)<=16 or any(not isinstance(field,str) for field in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid distinct fields")
    if type(include_null) is not bool:raise ValueError("Invalid null policy")
    mapper=inspect(query.model)
    if any(field not in mapper.column_attrs for field in fields):raise ValueError("Unknown field")
    stmt=query._select().with_only_columns(*(getattr(query.model,field) for field in fields),maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None:stmt=stmt.order_by(None)
    columns=tuple(stmt.subquery().c)
    selected=select(*columns).distinct()
    if not include_null:selected=selected.where(*(column.is_not(None) for column in columns))
    return query.session.scalar(select(func.count()).select_from(selected.subquery()))

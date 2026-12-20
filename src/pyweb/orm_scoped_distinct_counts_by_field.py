from sqlalchemy import inspect,select,func,case
from itertools import islice

def distinct_counts(query,fields,*,include_null=False):
    if isinstance(fields,(str,bytes)) or type(include_null) is not bool:raise ValueError("Invalid field selection")
    names=tuple(islice(fields,33))
    columns=inspect(query.model).column_attrs
    if not 1<=len(names)<=32 or any(not isinstance(n,str) or n not in columns for n in names) or len(set(names))!=len(names):raise ValueError("Invalid field selection")
    stmt=query._select().with_only_columns(*(getattr(query.model,n).label(n) for n in names),maintain_column_froms=True)
    if stmt._limit_clause is None and stmt._offset_clause is None:stmt=stmt.order_by(None)
    base=stmt.subquery()
    expressions=[]
    for name in names:
        column=base.c[name]
        count=func.count(func.distinct(column))
        if include_null:count=count+case((func.count()>func.count(column),1),else_=0)
        expressions.append(count)
    counts=query.session.execute(select(*expressions)).one()
    return dict(zip(names,counts))

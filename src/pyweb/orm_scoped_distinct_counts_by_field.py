from sqlalchemy import inspect,select,func
def distinct_counts(query,fields):
    names=tuple(fields)
    columns=inspect(query.model).column_attrs
    if not names or len(names)>32 or len(set(names))!=len(names) or any(name not in columns for name in names):raise ValueError("Invalid field selection")
    base=query._select().order_by(None).with_only_columns(*(getattr(query.model,name).label(name) for name in names)).subquery()
    counts=query.session.execute(select(*(func.count(func.distinct(base.c[name])) for name in names))).one()
    return dict(zip(names,counts))

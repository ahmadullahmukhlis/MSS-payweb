from sqlalchemy import select,func,case

def conditional_counts(query,conditions):
    if not isinstance(conditions,dict) or not 1<=len(conditions)<=32:raise ValueError("Invalid conditions")
    from sqlalchemy import inspect
    keys=inspect(query.model).primary_key
    if len(keys)!=1:raise ValueError("Single primary key required")
    if any(not isinstance(name,str) or not name.isidentifier() for name in conditions):raise ValueError("Invalid label")
    key=keys[0]
    scoped=query._select().with_only_columns(key,maintain_column_froms=True).subquery()
    stmt=select(*(func.count(case((predicate,1))).label(name) for name,predicate in conditions.items())).select_from(query.model).where(key.in_(select(list(scoped.c)[0])))
    return dict(query.session.execute(stmt).mappings().one())

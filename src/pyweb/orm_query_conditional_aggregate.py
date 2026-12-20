from sqlalchemy import select,func,case,inspect

def conditional_counts(query,conditions,*,include_total=False):
    if not isinstance(conditions,dict) or not 1<=len(conditions)<=32 or type(include_total) is not bool:raise ValueError("Invalid conditions")
    keys=inspect(query.model).primary_key
    if len(keys)!=1:raise ValueError("Single primary key required")
    if any(not isinstance(name,str) or not name.isidentifier() or len(name)>63 for name in conditions) or (include_total and "total" in conditions):raise ValueError("Invalid label")
    key=keys[0]
    scoped=query._select().with_only_columns(key,maintain_column_froms=True).subquery()
    fields=[func.count(case((predicate,1))).label(name) for name,predicate in conditions.items()]
    if include_total:fields.append(func.count().label("total"))
    stmt=select(*fields).select_from(query.model).where(key.in_(select(list(scoped.c)[0])))
    return dict(query.session.execute(stmt).mappings().one())

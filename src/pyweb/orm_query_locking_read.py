def lock_rows(query,*,nowait=False,skip_locked=False,shared=False,max_rows=None):
    if any(type(v) is not bool for v in (nowait,skip_locked,shared)) or (nowait and skip_locked) or (max_rows is not None and (type(max_rows) is not int or not 1<=max_rows<=10000)):raise ValueError("Invalid lock mode")
    if not query.session.in_transaction():raise RuntimeError("Transaction required")
    if query.session.get_bind().dialect.name!="postgresql":raise NotImplementedError("PostgreSQL required")
    statement=query._select()
    if max_rows is not None:
        existing=statement._limit_clause
        value=getattr(existing,"value",None)
        if existing is not None and (type(value) is not int or value<0):raise ValueError("Unsupported query limit")
        statement=statement.limit(max_rows if existing is None else min(max_rows,value))
    statement=statement.with_for_update(nowait=nowait,skip_locked=skip_locked,read=shared,of=query.model)
    return list(query.session.scalars(statement).unique())

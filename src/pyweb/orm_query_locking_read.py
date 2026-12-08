def lock_rows(query,*,nowait=False,skip_locked=False):
    if type(nowait) is not bool or type(skip_locked) is not bool or (nowait and skip_locked):raise ValueError("Invalid lock mode")
    if not query.session.in_transaction():raise RuntimeError("Transaction required")
    dialect=query.session.get_bind().dialect.name
    if dialect!="postgresql":raise NotImplementedError("PostgreSQL required")
    statement=query._select().with_for_update(nowait=nowait,skip_locked=skip_locked,of=query.model)
    return list(query.session.scalars(statement).unique())

from sqlalchemy import inspect
def _check(q):
    if q.session.get_bind().dialect.name not in ("postgresql","mysql","mariadb"):raise NotImplementedError("Row locks require supported server database")
    return q
def for_update(q):return _check(q)._new(q.statement.with_for_update())
def nowait(q):return _check(q)._new(q.statement.with_for_update(nowait=True))
def skip_locked(q):return _check(q)._new(q.statement.with_for_update(skip_locked=True))
def shared_lock(q):return _check(q)._new(q.statement.with_for_update(read=True))
def shared_nowait(q):return _check(q)._new(q.statement.with_for_update(read=True,nowait=True))
def shared_skip_locked(q):return _check(q)._new(q.statement.with_for_update(read=True,skip_locked=True))
def _pg(q):
    if q.session.get_bind().dialect.name!="postgresql":raise NotImplementedError("PostgreSQL required")
    return q
def key_share(q):return _pg(q)._new(q.statement.with_for_update(read=True,key_share=True))
def no_key_update(q):return _pg(q)._new(q.statement.with_for_update(key_share=True))
def lock_model(q):return _pg(q)._new(q.statement.with_for_update(of=q.model))
def lock_model_nowait(q):return _pg(q)._new(q.statement.with_for_update(of=q.model,nowait=True))
def lock_first(q):return for_update(q).first()
def lock_many(q,limit=100):
    if type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid limit")
    return for_update(q).limit(limit).get()

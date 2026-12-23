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

def lock_dialect(query):
    return _check(query).session.get_bind().dialect.name

def lock_policy(*,mode='exclusive',nowait=False,skip_locked=False,model_only=False):
    if mode not in ('exclusive','shared','key-share','no-key-update') or any(type(v) is not bool for v in (nowait,skip_locked,model_only)) or nowait and skip_locked:raise ValueError('Invalid lock policy')
    return {'mode':mode,'nowait':nowait,'skip_locked':skip_locked,'model_only':model_only}

def lock_require_transaction(query):
    _check(query)
    if not query.session.in_transaction():raise RuntimeError('Explicit transaction required')
    return query

def lock_with_policy(query,**options):
    p=lock_policy(**options);lock_require_transaction(query);dialect=lock_dialect(query)
    if dialect!='postgresql' and (p['mode'] in ('key-share','no-key-update') or p['model_only']):raise NotImplementedError('PostgreSQL lock mode required')
    return query._new(query.statement.with_for_update(read=p['mode'] in ('shared','key-share'),key_share=p['mode'] in ('key-share','no-key-update'),nowait=p['nowait'],skip_locked=p['skip_locked'],of=query.model if p['model_only'] else None))

def lock_selected_keys(query,identities,**options):
    if not isinstance(identities,(tuple,list)) or not 1<=len(identities)<=500:raise ValueError('Invalid key selection')
    lock_require_transaction(query)
    return lock_with_policy(query.where_keys(identities),**options)

def lock_first_checked(query,**options):
    row=lock_with_policy(query,**options).first()
    if row is None:raise LookupError('No lockable row')
    return row

def lock_bounded_rows(query,*,limit=100,**options):
    if type(limit) is not int or not 1<=limit<=500:raise ValueError('Invalid row budget')
    return lock_with_policy(query,**options).limit(limit).get()

def lock_exact_count(query,expected,**options):
    if type(expected) is not int or not 0<=expected<=499:raise ValueError('Invalid expected count')
    rows=lock_bounded_rows(query,limit=expected+1,**options)
    if len(rows)!=expected:raise LookupError('Lockable row count mismatch')
    return rows

def lock_apply(query,callback,*,limit=100,**options):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError('Callback required')
    rows=lock_bounded_rows(query,limit=limit,**options)
    return tuple(sync_call(callback,row) for row in rows)

def lock_identity_order(query):
    lock_require_transaction(query)
    columns=tuple(inspect(query.model).primary_key)
    if not columns:raise ValueError('Mapped primary key required')
    return query._new(query.statement.order_by(None).order_by(*columns))

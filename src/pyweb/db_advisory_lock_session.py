import hashlib
from sqlalchemy import text

def lock_key(namespace,key):
    if not isinstance(namespace,str) or not namespace or not isinstance(key,str) or not key: raise ValueError("Invalid lock identity")
    raw=namespace.encode()+b"\x00"+key.encode()
    return int.from_bytes(hashlib.sha256(raw).digest()[:8],"big",signed=True)

def try_transaction_lock(session,namespace,key):
    if session.get_bind().dialect.name!="postgresql": raise NotImplementedError("PostgreSQL required")
    return bool(session.execute(text("SELECT pg_try_advisory_xact_lock(:key)"),{"key":lock_key(namespace,key)}).scalar_one())

def advisory_identity(namespace,key):
    if any(not isinstance(v,str) or not 1<=len(v)<=256 or '\x00' in v for v in (namespace,key)):raise ValueError('Invalid lock identity')
    return namespace,key

def advisory_lock_selection(namespace,keys):
    if not isinstance(keys,(tuple,list)) or not 1<=len(keys)<=100 or any(not isinstance(k,str) for k in keys) or len(set(keys))!=len(keys):raise ValueError('Invalid lock selection')
    rows=tuple((lock_key(*advisory_identity(namespace,k)),k) for k in keys)
    if len({v[0] for v in rows})!=len(rows):raise ValueError('Advisory key collision')
    return tuple(sorted(rows))

def require_advisory_transaction(session):
    if not session.in_transaction():raise RuntimeError('Active transaction required')
    if session.get_bind().dialect.name!='postgresql':raise NotImplementedError('PostgreSQL required')
    return session

def try_shared_transaction_lock(session,namespace,key):
    require_advisory_transaction(session);identity=lock_key(*advisory_identity(namespace,key))
    return session.execute(text('SELECT pg_try_advisory_xact_lock_shared(:key)'),{'key':identity}).scalar_one() is True

def require_transaction_lock(session,namespace,key,*,shared=False):
    if type(shared) is not bool:raise ValueError('Invalid lock mode')
    require_advisory_transaction(session);advisory_identity(namespace,key)
    if not (try_shared_transaction_lock if shared else try_transaction_lock)(session,namespace,key):raise RuntimeError('Advisory lock unavailable')
    return session

def try_transaction_lock_batch(session,namespace,keys,*,shared=False):
    rows=advisory_lock_selection(namespace,keys);require_advisory_transaction(session)
    if type(shared) is not bool:raise ValueError('Invalid lock mode')
    class Unavailable(Exception):pass
    sql='SELECT pg_try_advisory_xact_lock_shared(:key)' if shared else 'SELECT pg_try_advisory_xact_lock(:key)'
    try:
        with session.begin_nested():
            for identity,_ in rows:
                if session.execute(text(sql),{'key':identity}).scalar_one() is not True:raise Unavailable()
    except Unavailable:return False
    return True

def require_transaction_lock_batch(session,namespace,keys,*,shared=False):
    if not try_transaction_lock_batch(session,namespace,keys,shared=shared):raise RuntimeError('Advisory lock selection unavailable')
    return session

def locked_transaction(db,namespace,keys,callback,*,shared=False):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError('Callback required')
    advisory_lock_selection(namespace,keys)
    with db.transaction() as session:
        require_transaction_lock_batch(session,namespace,keys,shared=shared)
        return sync_call(callback,session)

def advisory_lock_dependency(db,namespace,keys,*,shared=False):
    rows=advisory_lock_selection(namespace,keys);names=tuple(k for _,k in rows)
    if type(shared) is not bool:raise ValueError('Invalid lock mode')
    def dependency():
        with db.transaction() as session:yield require_transaction_lock_batch(session,namespace,names,shared=shared)
    return dependency

def advisory_lock_plan(namespace,keys,*,shared=False):
    if type(shared) is not bool:raise ValueError('Invalid mode')
    return {'mode':'shared' if shared else 'exclusive','keys':tuple(k for _,k in advisory_lock_selection(namespace,keys))}

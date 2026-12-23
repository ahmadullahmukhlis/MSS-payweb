"""Bounded transactional dispatch of authoritative Scout synchronization jobs."""
from .scout_sync import SearchSync

def enqueue_batch(sync, session, identities):
    """Validate all identities before dispatch; commit with the caller's write."""
    if not isinstance(sync, SearchSync):
        raise TypeError("SearchSync service required")
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=500:
        raise ValueError("Expected 1 to 500 record identities")
    validated=[sync._identity(identity) for identity in identities]
    if len(set(validated))!=len(validated):
        raise ValueError("Duplicate identities")
    if not session.in_transaction() or session.get_bind() is not sync.queue.db.engine:
        raise ValueError("Use the business database transaction")
    # pysqlite legacy transaction control may not issue BEGIN for a logical
    # SQLAlchemy transaction until the first write. A standalone SAVEPOINT
    # would then commit its changes on RELEASE, even if the caller rolls back.
    connection=session.connection()
    if connection.dialect.name=="sqlite":
        driver=connection.connection.driver_connection
        if getattr(driver,"in_transaction",None) is False:
            connection.exec_driver_sql("BEGIN")
    # A savepoint prevents a caught dispatch error from committing a partial batch.
    with session.begin_nested():
        return [sync.enqueue(session, identity) for identity in validated]

from sqlalchemy import select
from .orm_tools import sync_call

def sync_identity_selection(sync,identities,*,maximum=500):
    if not isinstance(sync,SearchSync) or type(maximum) is not int or not 1<=maximum<=500 or not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=maximum:
        raise ValueError("Invalid synchronization selection")
    ids=tuple(sync._identity(value) for value in identities)
    if len(set(ids))!=len(ids): raise ValueError("Duplicate identities")
    return ids

def sync_authorized_selection(sync,actor,identities,authorize,*,maximum=500):
    ids=sync_identity_selection(sync,identities,maximum=maximum)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,i) is not True for i in ids):
        raise PermissionError("Synchronization denied")
    return ids

def enqueue_authorized_batch(sync,session,actor,identities,authorize,*,maximum=500):
    ids=sync_authorized_selection(sync,actor,identities,authorize,maximum=maximum)
    return enqueue_batch(sync,session,ids)

def sync_transaction_check(sync,session):
    if not isinstance(sync,SearchSync) or not session.in_transaction() or session.get_bind() is not sync.queue.db.engine:
        raise ValueError("Use the business database transaction")
    if session.new or session.dirty or session.deleted:
        raise ValueError("Flush pending business changes first")
    return session

def sync_scoped_identities(sync,session,actor,scope,*,after=0,limit=100):
    sync_transaction_check(sync,session)
    if actor is None or not callable(scope) or type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500:
        raise ValueError("Invalid synchronization scope")
    predicate=sync_call(scope,actor)
    if predicate is None or type(predicate) is bool:
        raise PermissionError("Explicit SQL scope required")
    stmt=select(sync.pk).where(predicate,sync.pk>after)
    if hasattr(sync.model,"deleted_at"): stmt=stmt.where(sync.model.deleted_at.is_(None))
    ids=tuple(session.scalars(stmt.order_by(sync.pk).limit(limit+1)))
    return {"identities":ids[:limit],"next_after":ids[limit-1] if len(ids)>limit else None}

def enqueue_scoped_page(sync,session,actor,scope,authorize,*,after=0,limit=100):
    page=sync_scoped_identities(sync,session,actor,scope,after=after,limit=limit)
    jobs=enqueue_authorized_batch(sync,session,actor,page["identities"],authorize) if page["identities"] else []
    return {**page,"jobs":tuple(jobs)}

def sync_scope_plan(sync,session,actor,scope,authorize,*,after=0,limit=100):
    page=sync_scoped_identities(sync,session,actor,scope,after=after,limit=limit)
    if page["identities"]: sync_authorized_selection(sync,actor,page["identities"],authorize)
    return {**page,"count":len(page["identities"])}

def sync_plan_digest(sync,plan):
    import hashlib,json
    if not isinstance(plan,dict) or set(plan)!={"identities","next_after","count"}:
        raise ValueError("Invalid plan")
    ids=sync_identity_selection(sync,plan["identities"]) if plan["identities"] else ()
    if type(plan["count"]) is not int or plan["count"]!=len(ids) or plan["next_after"] is not None and (not ids or plan["next_after"]!=ids[-1]):
        raise ValueError("Invalid plan")
    return hashlib.sha256(json.dumps({"job":sync.job,"index":sync.engine.index,"identities":ids,"next_after":plan["next_after"]},sort_keys=True,separators=(",",":")).encode()).hexdigest()

def enqueue_confirmed_scope(sync,session,actor,scope,authorize,*,expected_digest,after=0,limit=100):
    import hmac
    plan=sync_scope_plan(sync,session,actor,scope,authorize,after=after,limit=limit)
    if not isinstance(expected_digest,str) or not expected_digest.isascii() or not hmac.compare_digest(sync_plan_digest(sync,plan),expected_digest):
        raise ValueError("Synchronization selection changed")
    jobs=enqueue_authorized_batch(sync,session,actor,plan["identities"],authorize) if plan["identities"] else []
    return {**plan,"jobs":tuple(jobs)}

def enqueue_model_records(sync,session,actor,records,authorize):
    from sqlalchemy import inspect
    if not isinstance(records,(list,tuple)) or not 1<=len(records)<=500:
        raise ValueError("Invalid records")
    ids=[]
    for record in records:
        if not isinstance(record,sync.model): raise TypeError("Unexpected model")
        state=inspect(record)
        if not state.persistent or state.session is not session: raise ValueError("Persistent record in business session required")
        ids.append(state.identity[0])
    return enqueue_authorized_batch(sync,session,actor,ids,authorize)

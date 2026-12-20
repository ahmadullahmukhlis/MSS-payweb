from sqlalchemy import event
from itertools import islice

def invalidate_after_commit(session,cache,keys):
    if isinstance(keys,(str,bytes)):raise ValueError("Invalid keys")
    raw=tuple(islice(keys,501))
    if not 1<=len(raw)<=500 or any(not isinstance(k,str) or not 1<=len(k)<=1024 for k in raw):raise ValueError("Invalid keys")
    keys=tuple(dict.fromkeys(raw))
    if not session.in_transaction() or session.in_nested_transaction():raise RuntimeError("Root transaction required")
    root=session.get_transaction()
    active=True
    def committed(s):
        nonlocal active
        if active and s.get_transaction() is root and not s.in_nested_transaction():
            active=False
            for key in keys:cache.forget(key)
    def ended(s,transaction):
        nonlocal active
        if transaction is root:active=False
    event.listen(session,"after_commit",committed)
    event.listen(session,"after_transaction_end",ended)
    def cancel():
        nonlocal active
        active=False
        if event.contains(session,"after_commit",committed):event.remove(session,"after_commit",committed)
        if event.contains(session,"after_transaction_end",ended):event.remove(session,"after_transaction_end",ended)
    return cancel

def normalize_keys(keys):
    from itertools import islice
    if isinstance(keys,(str,bytes)):raise ValueError("Expected key collection")
    keys=tuple(islice(keys,501))
    if not keys or len(keys)>500 or any(not isinstance(k,str) or not k or len(k)>1024 for k in keys):raise ValueError("Invalid keys")
    return tuple(dict.fromkeys(keys))

def merge_keys(*groups):
    from itertools import chain
    return normalize_keys(chain.from_iterable(normalize_keys(g) for g in groups))

def require_root(session):
    if not session.in_transaction() or session.in_nested_transaction():raise RuntimeError("Root transaction required")
    root=session.get_transaction()
    if root is None:raise RuntimeError("Root transaction unavailable")
    return root

def plan_invalidation(session,keys):
    return {"root":require_root(session),"keys":normalize_keys(keys)}

def plan_is_current(session,plan):
    return session.in_transaction() and not session.in_nested_transaction() and session.get_transaction() is plan["root"]

def apply_keys(cache,keys):
    keys=normalize_keys(keys);completed=[];failed=[]
    for key in keys:
        try:cache.forget(key)
        except Exception:failed.append(key)
        else:completed.append(key)
    return {"completed":tuple(completed),"failed":tuple(failed)}

def retry_failed_keys(cache,report):
    keys=report["failed"]
    return apply_keys(cache,keys) if keys else {"completed":(),"failed":()}

def require_invalidation(report):
    if report["failed"]:raise RuntimeError("Cache invalidation incomplete")
    return report

def managed_invalidation(session,cache,keys):
    from contextlib import contextmanager
    @contextmanager
    def scope():
        plan=plan_invalidation(session,keys)
        report={"committed":False,"completed":(),"failed":()}
        def committed(s):
            if not report["committed"] and plan_is_current(s,plan):
                report["committed"]=True
                report.update(apply_keys(cache,plan["keys"]))
        event.listen(session,"after_commit",committed)
        try:yield report
        finally:event.remove(session,"after_commit",committed)
    return scope()

def invalidation_status(report):
    if not report["committed"]:return "not-committed"
    return "incomplete" if report["failed"] else "complete"


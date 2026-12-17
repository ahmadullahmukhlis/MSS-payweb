from sqlalchemy import event

def invalidate_after_commit(session,cache,keys):
    keys=tuple(dict.fromkeys(keys))
    if not keys or any(not isinstance(k,str) or not k for k in keys):raise ValueError("Invalid keys")
    if not session.in_transaction() or session.in_nested_transaction():raise RuntimeError("Root transaction required")
    root=session.get_transaction()
    def committed(s):
        if s.get_transaction() is root and not s.in_nested_transaction():
            for key in keys:cache.forget(key)
    def ended(s,transaction):
        if transaction is root:
            event.remove(s,"after_commit",committed)
            # removal of this listener must not occur during its dispatch
    # Use a session-specific listener; caller owns the short-lived session.
    event.listen(session,"after_commit",committed)
    return lambda:event.remove(session,"after_commit",committed)

def normalize_keys(keys):
    from itertools import islice
    if isinstance(keys,str):raise ValueError("Expected key collection")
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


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

def invalidation_plan_keys(session,plan):
    if not isinstance(plan,dict) or set(plan)!={'root','keys'} or not plan_is_current(session,plan): raise RuntimeError('Stale invalidation plan')
    return normalize_keys(plan['keys'])

def invalidation_merge_plans(session,*plans):
    if not 1<=len(plans)<=32: raise ValueError('Invalid plans')
    return plan_invalidation(session,merge_keys(*(invalidation_plan_keys(session,v) for v in plans)))

def invalidation_require_budget(session,plan,maximum):
    if type(maximum) is not int or not 1<=maximum<=500: raise ValueError('Invalid budget')
    keys=invalidation_plan_keys(session,plan)
    if len(keys)>maximum: raise ValueError('Invalidation budget exceeded')
    return keys

def invalidation_plan_report(session,plan):
    keys=invalidation_plan_keys(session,plan)
    return {'count':len(keys),'keys':keys}

def invalidation_observe_plan(session,cache,plan):
    return managed_invalidation(session,cache,invalidation_plan_keys(session,plan))

def invalidation_validate_report(report):
    if not isinstance(report,dict) or set(report)!={'committed','completed','failed'} or type(report['committed']) is not bool: raise ValueError('Invalid report')
    a,b=report['completed'],report['failed']
    if any(not isinstance(v,(list,tuple)) or len(v)>500 or any(not isinstance(k,str) or not k for k in v) or len(set(v))!=len(v) for v in (a,b)) or len(a)+len(b)>500 or any(len(k)>1024 for k in (*a,*b)) or set(a)&set(b) or not report['committed'] and (a or b): raise ValueError('Invalid report')
    return {'committed':report['committed'],'completed':tuple(a),'failed':tuple(b)}

def invalidation_reconcile(report,keys):
    row=invalidation_validate_report(report);keys=normalize_keys(keys)
    if row['committed'] and set((*row['completed'],*row['failed']))!=set(keys): raise ValueError('Invalidation inventory mismatch')
    return row

def invalidation_retry_report(cache,report):
    row=invalidation_validate_report(report)
    if not row['committed']: raise RuntimeError('Transaction not committed')
    retry=retry_failed_keys(cache,row)
    return {'committed':True,'completed':(*row['completed'],*retry['completed']),'failed':retry['failed']}

def invalidation_require_complete(report,keys):
    row=invalidation_reconcile(report,keys)
    if not row['committed'] or row['failed']: raise RuntimeError('Invalidation incomplete')
    return row

def invalidation_plan_authorized(session,keys,*,actor,authorize):
    from .orm_tools import sync_call
    rows=normalize_keys(keys)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in rows): raise PermissionError('Invalidation denied')
    return plan_invalidation(session,rows)


def invalidation_retry_authorized(cache,report,keys,*,actor,authorize):
    """Authorize all failed keys against the original committed inventory."""
    from .orm_tools import sync_call
    row=invalidation_reconcile(report,keys)
    if not row["committed"]:raise RuntimeError("Transaction not committed")
    if actor is None or not callable(authorize):raise PermissionError("Invalidation denied")
    for key in row["failed"]:
        if sync_call(authorize,actor,key) is not True:raise PermissionError("Invalidation denied")
    return invalidation_retry_report(cache,row)

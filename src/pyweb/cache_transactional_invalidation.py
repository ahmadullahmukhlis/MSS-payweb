from sqlalchemy import event
from itertools import islice

def invalidate_after_commit(session,cache,keys):
    if not session.in_transaction() or session.in_nested_transaction():raise RuntimeError("Outer transaction required")
    if isinstance(keys,(str,bytes)):raise ValueError("Invalid keys")
    raw=tuple(islice(keys,501))
    if not 1<=len(raw)<=500 or any(not isinstance(k,str) or not 1<=len(k)<=1024 for k in raw):raise ValueError("Invalid keys")
    keys=tuple(dict.fromkeys(raw))
    root=session.get_transaction()
    state={"committed":False,"active":True}
    def committed(s):
        if state["active"] and s.get_transaction() is root and not s.in_nested_transaction():state["committed"]=True
    def ended(s,transaction):
        if transaction is root and state["active"]:
            state["active"]=False
            if state["committed"]:
                for key in keys:cache.forget(key)
    event.listen(session,"after_commit",committed)
    event.listen(session,"after_transaction_end",ended)
    def detach():
        state["active"]=False
        if event.contains(session,"after_commit",committed):event.remove(session,"after_commit",committed)
        if event.contains(session,"after_transaction_end",ended):event.remove(session,"after_transaction_end",ended)
    return detach

def validate_invalidation_keys(keys):
    from itertools import islice
    if isinstance(keys,(str,bytes)):raise ValueError("Expected keys")
    rows=tuple(islice(keys,501))
    if not rows or len(rows)>500 or any(not isinstance(k,str) or not 1<=len(k)<=250 for k in rows):raise ValueError("Invalid keys")
    return tuple(dict.fromkeys(rows))

def invalidation_request(session,cache,keys):
    keys=validate_invalidation_keys(keys)
    if not session.in_transaction() or session.in_nested_transaction() or not callable(getattr(cache,"forget",None)):raise RuntimeError("Outer transaction and cache required")
    root=session.get_transaction()
    if root is None:raise RuntimeError("Outer transaction required")
    return root,keys

def invalidate_keys(cache,keys):
    from .orm_tools import sync_call
    keys=validate_invalidation_keys(keys);completed=[];failures={}
    for key in keys:
        try:sync_call(cache.forget,key)
        except Exception as exc:failures[key]=type(exc).__name__
        else:completed.append(key)
    return {"completed":tuple(completed),"failures":failures}

def retry_invalidation(cache,result):
    failed=tuple(result["failures"])
    return invalidate_keys(cache,failed) if failed else {"completed":(),"failures":{}}

def invalidation_summary(result):
    return {"completed":len(result["completed"]),"failed":len(result["failures"]),"successful":not result["failures"]}

def require_invalidation_success(result):
    if result["failures"]:raise RuntimeError("Cache invalidation incomplete")
    return result

def register_one_shot(session,cache,keys):
    root,keys=invalidation_request(session,cache,keys)
    state={"status":"pending","committed":False,"result":None}
    def committed(s):
        if state["status"]=="pending" and not s.in_nested_transaction() and s.get_transaction() is root:state["committed"]=True
    def ended(s,transaction):
        if transaction is not root or state["status"]!="pending":return
        state["status"]="rolled_back"
        if state["committed"]:
            state["status"]="completed"
            state["result"]=invalidate_keys(cache,keys)
    event.listen(session,"after_commit",committed)
    try:event.listen(session,"after_transaction_end",ended)
    except Exception:
        event.remove(session,"after_commit",committed)
        raise
    return state,(committed,ended)

def detach_registration(session,registration):
    state,(committed,ended)=registration
    if state["status"]=="pending":raise RuntimeError("Transaction has not ended")
    for name,callback in (("after_commit",committed),("after_transaction_end",ended)):
        if event.contains(session,name,callback):event.remove(session,name,callback)
    return state

def registration_report(registration):
    state,_=registration
    result=state["result"]
    return {"status":state["status"],"outcome":None if result is None else invalidation_summary(result)}

def require_committed_invalidation(registration):
    state,_=registration
    if state["status"]!="completed" or state["result"] is None:raise RuntimeError("Invalidation not committed")
    return require_invalidation_success(state["result"])

def invalidation_result_validate(result):
    if not isinstance(result, dict) or set(result) != {"completed", "failures"}:
        raise ValueError("invalid result")
    completed = result["completed"]
    failures = result["failures"]
    if not isinstance(completed, (tuple, list)) or not isinstance(failures, dict):
        raise ValueError("invalid result")
    keys = tuple(completed) + tuple(failures)
    if keys:
        validate_invalidation_keys(keys)
    if len(set(keys)) != len(keys) or any(not isinstance(error, str) or not error for error in failures.values()):
        raise ValueError("invalid result")
    return {"completed": tuple(completed), "failures": dict(failures)}


def invalidation_result_document(result):
    validated = invalidation_result_validate(result)
    return {"completed": list(validated["completed"]), "failures": validated["failures"]}


def invalidation_result_load(document):
    return invalidation_result_validate(document)


def invalidation_result_keys(result):
    row = invalidation_result_validate(result)
    return row["completed"] + tuple(row["failures"])


def invalidation_reconcile(previous, retry):
    previous = invalidation_result_validate(previous)
    retry = invalidation_result_validate(retry)
    if set(invalidation_result_keys(retry)) != set(previous["failures"]):
        raise ValueError("retry must match failed keys")
    return {"completed": previous["completed"] + retry["completed"], "failures": retry["failures"]}


def invalidation_retry_round(cache, previous):
    previous = invalidation_result_validate(previous)
    if not previous["failures"]:
        return previous
    return invalidation_reconcile(previous, invalidate_keys(cache, tuple(previous["failures"])))


def invalidation_retry_limit(cache, previous, *, attempts=3):
    if type(attempts) is not int or not 0 <= attempts <= 20:
        raise ValueError("invalid attempts")
    result = invalidation_result_validate(previous)
    for _ in range(attempts):
        if not result["failures"]:
            break
        result = invalidation_retry_round(cache, result)
    return result


def invalidation_authorized(cache, keys, *, actor, authorize):
    from .orm_tools import sync_call
    keys = validate_invalidation_keys(keys)
    if actor is None or not callable(authorize) or any(sync_call(authorize, actor, key) is not True for key in keys):
        raise PermissionError("invalidation denied")
    return invalidate_keys(cache, keys)


def invalidation_combine(results):
    completed = []
    failures = {}
    seen = set()
    for result in results:
        row = invalidation_result_validate(result)
        keys = invalidation_result_keys(row)
        if seen.intersection(keys):
            raise ValueError("overlapping invalidation results")
        seen.update(keys)
        if len(seen) > 500:
            raise ValueError("too many keys")
        completed.extend(row["completed"])
        failures.update(row["failures"])
    return {"completed": tuple(completed), "failures": failures}


def invalidation_pending_report(result):
    row = invalidation_result_validate(result)
    return {"completed_count": len(row["completed"]), "pending_count": len(row["failures"]),
            "pending_keys": tuple(row["failures"]), "successful": not row["failures"]}


def scoped_invalidation(session,cache,keys,*,actor,authorize,require_success=False):
    """Register invalidation during an existing outer transaction.

    The scope must enclose commit/rollback, not merely the transaction body.
    If it exits before the transaction ends, it detaches without invalidation.
    An invalidation failure cannot roll back an already committed transaction.
    """
    from contextlib import contextmanager
    from .orm_tools import sync_call
    keys=validate_invalidation_keys(keys)
    if type(require_success) is not bool:
        raise ValueError("Invalid success policy")
    if actor is None or not callable(authorize) or any(
        sync_call(authorize,actor,key) is not True for key in keys
    ):
        raise PermissionError("Invalidation denied")

    @contextmanager
    def scope():
        registration=register_one_shot(session,cache,keys)
        state,callbacks=registration
        try:
            yield state
        finally:
            if state["status"]=="pending":
                state["status"]="detached"
            detach_registration(session,registration)
        if require_success and state["status"]=="completed":
            require_committed_invalidation(registration)
    return scope()

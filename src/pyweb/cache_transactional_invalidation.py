from sqlalchemy import event

def invalidate_after_commit(session,cache,keys):
    if not session.in_transaction() or session.in_nested_transaction():raise RuntimeError("Outer transaction required")
    keys=tuple(dict.fromkeys(keys))
    if not 1<=len(keys)<=500 or any(not isinstance(k,str) or not k for k in keys):raise ValueError("Invalid keys")
    # Use transaction end to distinguish outer commits from savepoints.
    state={"committed":False}
    def committed(s):
        if not s.in_nested_transaction():state["committed"]=True
    def ended(s,transaction):
        if transaction.parent is None:
            if state["committed"]:
                for key in keys:cache.forget(key)
            state["committed"]=False
    event.listen(session,"after_commit",committed)
    event.listen(session,"after_transaction_end",ended,once=False)
    # Session must be discarded after its unit of work.

def validate_invalidation_keys(keys):
    from itertools import islice
    if isinstance(keys,str):raise ValueError("Expected keys")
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
    keys=validate_invalidation_keys(keys);completed=[];failures={}
    for key in keys:
        try:cache.forget(key)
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

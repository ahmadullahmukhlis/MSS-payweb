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

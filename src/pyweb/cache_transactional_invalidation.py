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

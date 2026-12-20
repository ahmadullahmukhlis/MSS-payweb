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

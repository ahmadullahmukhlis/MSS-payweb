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

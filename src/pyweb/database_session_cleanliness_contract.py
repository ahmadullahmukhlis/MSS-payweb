from contextlib import contextmanager

def pending_changes(session,*,net_only=False):
    if type(net_only) is not bool:raise ValueError("Invalid cleanliness policy")
    dirty=sum(1 for row in session.dirty if not net_only or session.is_modified(row,include_collections=True))
    return {"new":len(session.new),"dirty":dirty,"deleted":len(session.deleted)}

@contextmanager
def clean_session(db,*,net_only=False):
    if type(net_only) is not bool:raise ValueError("Invalid cleanliness policy")
    with db.transaction() as session:
        yield session
        if any(pending_changes(session,net_only=net_only).values()):raise RuntimeError("Unflushed ORM changes")

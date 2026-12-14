def verify_commit_visibility(db,write,read,*,expected):
    if not callable(write) or not callable(read):raise TypeError("Callbacks required")
    with db.transaction() as session:write(session)
    with db.transaction() as session:actual=read(session)
    if actual!=expected:raise AssertionError("Committed value not visible in a new session")
    return actual

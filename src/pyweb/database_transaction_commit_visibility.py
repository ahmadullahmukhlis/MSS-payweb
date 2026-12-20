import operator

def verify_commit_visibility(db,write,read,*,expected,compare=operator.eq):
    if not all(callable(fn) for fn in (write,read,compare)):raise TypeError("Callbacks required")
    with db.transaction() as session:write(session)
    with db.transaction() as session:actual=read(session)
    matched=compare(actual,expected)
    if type(matched) is not bool:raise TypeError("Expected boolean comparison result")
    if not matched:raise AssertionError("Committed value not visible in a new session")
    return actual

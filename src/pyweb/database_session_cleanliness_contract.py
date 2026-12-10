from contextlib import contextmanager
@contextmanager
def clean_session(db):
    with db.transaction() as session:
        yield session
        if session.new or session.dirty or session.deleted:raise RuntimeError("Unflushed ORM changes")

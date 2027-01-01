from sqlalchemy import text
from pyweb.database import Database


def test_named_preview_reads_own_writes_without_persisting():
    db = Database("sqlite://")
    try:
        with db.transaction() as session:
            session.execute(text("CREATE TABLE preview_rows (id INTEGER PRIMARY KEY)"))
        def insert(session):
            session.execute(text("INSERT INTO preview_rows VALUES (1)"))
            return 1
        def count(session):
            return session.scalar(text("SELECT COUNT(*) FROM preview_rows"))
        assert db.rollback_named_preview({"insert": insert, "count": count}) == {"insert": 1, "count": 1}
        assert db.run_named_sequence({"count": count}) == {"count": 0}
    finally:
        db.engine.dispose()

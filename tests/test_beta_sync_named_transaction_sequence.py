import pytest
from sqlalchemy import text
from pyweb.database import Database


def test_named_sequence_returns_ordered_results_and_rolls_back():
    db = Database("sqlite://")
    try:
        with db.transaction() as session:
            session.execute(text("CREATE TABLE sample (id INTEGER PRIMARY KEY)"))
        def insert(session):
            session.execute(text("INSERT INTO sample VALUES (1)"))
            return "inserted"
        def count(session):
            return session.scalar(text("SELECT COUNT(*) FROM sample"))
        def fail(session):
            session.execute(text("INSERT INTO sample VALUES (2)"))
            raise RuntimeError("rollback")
        result = db.run_named_sequence({"insert": insert, "count": count})
        assert list(result.items()) == [("insert", "inserted"), ("count", 1)]
        with pytest.raises(RuntimeError, match="rollback"):
            db.run_named_sequence({"fail": fail})
        assert db.run_named_sequence({"count": count}) == {"count": 1}
    finally:
        db.engine.dispose()

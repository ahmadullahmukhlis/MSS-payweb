import pytest
from sqlalchemy import text
from pyweb.database import Database


def test_expected_counts_rollback():
    db = Database("sqlite://")
    try:
        with db.transaction() as session:
            session.execute(text("CREATE TABLE sample (id INTEGER PRIMARY KEY)"))
        ops = {"insert": (text("INSERT INTO sample VALUES (1)"), {}),
               "delete": (text("DELETE FROM sample WHERE id=2"), {})}
        with pytest.raises(ValueError, match="Unexpected row count"):
            db.execute_named_transaction(ops, expected_counts={"delete": 1})
        assert db.scalar(text("SELECT COUNT(*) FROM sample")) == 0
        assert db.execute_named_transaction(ops, expected_counts={"insert": 1, "delete": 0}) == {"insert": 1, "delete": 0}
    finally:
        db.engine.dispose()

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from pyweb.database import Database


def test_named_statements_rollback_on_failure():
    db = Database("sqlite://")
    try:
        with db.transaction() as session:
            session.execute(text("CREATE TABLE sample (id INTEGER PRIMARY KEY)"))
        stmt = text("INSERT INTO sample VALUES (:id)")
        assert db.execute_named_transaction({"first": (stmt, {"id": 1}), "second": (stmt, {"id": 2})}) == {"first": 1, "second": 1}
        with pytest.raises(IntegrityError):
            db.execute_named_transaction({"third": (stmt, {"id": 3}), "duplicate": (stmt, {"id": 1})})
        with db.transaction() as session:
            assert session.scalar(text("SELECT COUNT(*) FROM sample")) == 2
    finally:
        db.engine.dispose()

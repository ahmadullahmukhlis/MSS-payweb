import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from pyweb.database import Database


def test_database_transaction_batch_and_scalar_map():
    db = Database("sqlite://")
    try:
        db.execute(text("CREATE TABLE beta_batch (id INTEGER PRIMARY KEY, value INTEGER NOT NULL)"))
        insert = text("INSERT INTO beta_batch (id, value) VALUES (:id, :value)")
        assert db.execute_transaction([
            (insert, {"id": 1, "value": 10}),
            (insert, {"id": 2, "value": 20}),
        ]) == (1, 1)
        assert db.scalar_map({
            "count": (text("SELECT COUNT(*) FROM beta_batch"), {}),
            "total": (text("SELECT SUM(value) FROM beta_batch"), {}),
        }) == {"count": 2, "total": 30}
        with pytest.raises(IntegrityError):
            db.execute_transaction([
                (insert, {"id": 3, "value": 30}),
                (insert, {"id": 1, "value": 99}),
            ])
        assert db.sole_row_or_none(text("SELECT value FROM beta_batch WHERE id=3")) is None
        with pytest.raises(ValueError, match="Unexpected affected row count"):
            db.execute_expect(text("UPDATE beta_batch SET value=99"), expected=1)
        assert db.sole_row(text("SELECT value FROM beta_batch WHERE id=1")) == {"value": 10}
    finally:
        db.dispose()

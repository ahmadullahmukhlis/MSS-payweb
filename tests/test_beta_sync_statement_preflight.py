import pytest
from sqlalchemy import text
from pyweb.database import Database


def test_invalid_statement_never_opens_transaction(monkeypatch):
    db = Database("sqlite://")
    try:
        def unexpected():
            raise AssertionError("Transaction must not open")
        monkeypatch.setattr(db, "transaction", unexpected)
        with pytest.raises(ValueError, match="Invalid transaction operations"):
            db.execute_transaction([(text("SELECT 1"), {}), ("invalid", {})])
    finally:
        db.engine.dispose()

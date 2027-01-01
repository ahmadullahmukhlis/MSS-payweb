import pytest
from sqlalchemy import text
from pyweb.database import Database


def test_scalar_map_preflights_all_statements(monkeypatch):
    db = Database("sqlite://")
    try:
        assert db.scalar_map({"a": (text("SELECT :n"), {"n": 1})}) == {"a": 1}
        def unexpected():
            raise AssertionError("Transaction must not open")
        monkeypatch.setattr(db, "transaction", unexpected)
        with pytest.raises(ValueError, match="Invalid statement mapping"):
            db.scalar_map({"a": (text("SELECT 1"), {}), "b": ("invalid", {})})
    finally:
        db.engine.dispose()

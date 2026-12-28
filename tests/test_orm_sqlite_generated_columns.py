import pytest
from pyweb import orm_sqlite_generated_columns as api

import sqlite3


@pytest.fixture
def db():
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript("""CREATE TABLE items(a INTEGER, b AS (a+1), c AS (a*2) STORED);""")
        yield conn
    finally:
        conn.close()


def test_modes(db):
    assert api.column_modes(db, "items") == {"a": "ordinary", "b": "virtual", "c": "stored"}


def test_stored(db):
    assert api.generated_fields(db, "items", stored_only=True) == ("c",)


def test_projection(db):
    assert api.insert_projection(db, "items", {"a": 2, "b": 7}) == {"a": 2}


def test_guard(db):
    with pytest.raises(ValueError):
        api.require_writable(db, "items", ["a", "c"])


def test_diff(db):
    assert api.mode_changes({"b": "stored"}, {"b": "virtual"}) == {"b": ("stored", "virtual")}

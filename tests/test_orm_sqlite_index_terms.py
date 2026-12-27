import pytest
from pyweb import orm_sqlite_index_terms as api

import sqlite3


@pytest.fixture
def db():
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript("""CREATE TABLE t(a TEXT, b INTEGER);
CREATE INDEX mixed ON t(a COLLATE NOCASE DESC, b ASC);
CREATE UNIQUE INDEX partial ON t(a) WHERE b>0;
CREATE UNIQUE INDEX full_b ON t(b);
CREATE INDEX expr ON t(lower(a));""")
        yield conn
    finally:
        conn.close()


def test_sort(db):
    assert api.index_terms(db, "mixed")[0][:3] == ("a", "desc", "NOCASE")


def test_expression(db):
    assert api.expression_positions(db, "expr") == (0,)


def test_scan(db):
    assert api.supports_order(db, "mixed", [("a", "asc", "nocase"), ("b", "desc", "binary")])
    assert not api.supports_order(db, "mixed", [("a", "asc", "binary")])


def test_cover(db):
    assert api.covers_columns(db, "mixed", ["a", "b"])
    assert not api.covers_columns(db, "expr", ["a"])


def test_unique(db):
    assert api.unconditional_unique(db, "t") == {"full_b": ("b",)}

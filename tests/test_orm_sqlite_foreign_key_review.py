import pytest
from pyweb import orm_sqlite_foreign_key_review as api

import sqlite3


@pytest.fixture
def db():
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript("""PRAGMA foreign_keys=OFF;
CREATE TABLE parent(a, b, PRIMARY KEY(a,b));
CREATE TABLE child(x NOT NULL,y,FOREIGN KEY(x,y) REFERENCES parent(a,b) ON DELETE SET NULL);
INSERT INTO child VALUES(1,2);""")
        yield conn
    finally:
        conn.close()


def test_composite(db):
    assert api.relationships(db, "child")[0]["references"] == ("a", "b")


def test_indexes(db):
    assert api.unindexed_children(db, "child")
    db.execute("CREATE INDEX ix ON child(x,y)")
    assert not api.unindexed_children(db, "child")


def test_null(db):
    assert api.null_action_conflicts(db, "child")[0]["fields"] == ("x", "y")


def test_orphans(db):
    assert api.violations(db, "child") == [("child", 1, "parent", 0)]


def test_enforcement(db):
    with pytest.raises(ValueError):
        api.require_enforced(db, "child")
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("INSERT INTO parent VALUES(1,2)")
    assert api.require_enforced(db, "child")

import sqlite3
import pytest
from pyweb.scout_sqlite_fts import SQLiteSearch,literal_query
def test_search():
    db=sqlite3.connect(":memory:");s=SQLiteSearch(db)
    try:s.install()
    except sqlite3.OperationalError as exc:
        if "no such module" in str(exc):pytest.skip("SQLite FTS5 unavailable")
        raise
    s.index_many([("a","Hello world","text"),("b","Other","text")])
    assert s.search("hello")[0]["id"]=="a"
    assert s.count()==2
    s.index("a","Updated","text")
    assert s.count("hello")==0
    assert s.delete("b")==1
    db.close()
def test_literal():
    assert literal_query("hello OR world")=='"hello" AND "OR" AND "world"'

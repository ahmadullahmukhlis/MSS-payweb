import sqlite3
import pytest
from pyweb.scout_sqlite_fts import SQLiteSearch

def setup():
    db=sqlite3.connect(":memory:")
    search=SQLiteSearch(db)
    try:search.install()
    except sqlite3.OperationalError as exc:
        if "no such module" in str(exc):pytest.skip("SQLite FTS5 unavailable")
        raise
    return db,search

def test_batch_does_not_commit_caller_transaction():
    db,s=setup()
    s.index_many([("one","hello","text"),("two","hello","text")])
    assert db.in_transaction and s.count()==2
    db.rollback()
    assert s.count()==0

def test_failed_single_update_preserves_previous_document(monkeypatch):
    db,s=setup()
    s.index("one","old","text")
    db.commit()
    original=s._index_validated
    def failure(identity,title,body):
        original(identity,title,body)
        raise RuntimeError("failed")
    monkeypatch.setattr(s,"_index_validated",failure)
    with pytest.raises(RuntimeError):s.index("one","new","text")
    assert s.count("old")==1 and s.count("new")==0

def test_batch_failure_rolls_back_batch_only(monkeypatch):
    db,s=setup()
    s.index("base","base","text")
    original=s._index_validated
    def fail_second(identity,title,body):
        original(identity,title,body)
        if identity=="two":raise RuntimeError("failed")
    monkeypatch.setattr(s,"_index_validated",fail_second)
    with pytest.raises(RuntimeError):s.index_many([("one","new","text"),("two","new","text")])
    assert s.count()==1 and s.count("base")==1
    db.rollback()
    assert s.count()==0

def test_empty_batch_does_not_open_transaction():
    db,s=setup()
    s.index_many([])
    assert not db.in_transaction

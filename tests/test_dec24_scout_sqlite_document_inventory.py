import sqlite3
import pytest
from pyweb.scout_sqlite_fts import SQLiteSearch

@pytest.fixture
def index():
    connection=sqlite3.connect(":memory:")
    try:
        engine=SQLiteSearch(connection)
        engine.install()
        engine.index_many([("a","Apple","fresh apple"),("b","Banana","yellow fruit"),("c","Apple pie","baked apple pie")])
        connection.commit()
        yield engine
    finally:connection.close()

def test_document_inventory_and_cursor(index):
    assert index.get_document("a")=={"id":"a","title":"Apple","body":"fresh apple"}
    assert index.get_document("missing") is None
    first=index.documents(limit=2)
    assert [v["id"] for v in first["data"]]==["a","b"]
    assert first["next_after"]=="b"
    assert index.documents(after="b",limit=2)["data"]==({"id":"c","title":"Apple pie"},)
    assert index.documents(after="c")["next_after"] is None

def test_batch_deletion_and_caller_rollback(index):
    assert index.delete_many(["a","missing"])=={"deleted":1,"missing":("missing",)}
    assert index.get_document("a") is None
    assert index.connection.in_transaction
    index.connection.rollback()
    assert index.get_document("a") is not None

def test_require_all_and_duplicate_preflight(index):
    with pytest.raises(LookupError):
        index.delete_many(["a","missing"],require_all=True)
    assert index.get_document("a") is not None
    with pytest.raises(ValueError):
        index.delete_many(["a","a"])
    assert index.count()==3

def test_snippets_preserve_rank_and_literal_query(index):
    rows=index.search_snippets("apple",tokens=5)
    assert [r["id"] for r in rows]==[r["id"] for r in index.search("apple")]
    assert all("apple" in r["snippet"].lower() for r in rows)
    with pytest.raises(ValueError):index.search_snippets("apple",tokens=True)
    with pytest.raises(ValueError):index.documents(after=[])

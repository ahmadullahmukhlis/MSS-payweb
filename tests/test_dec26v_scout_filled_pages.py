import sqlite3
from datetime import datetime,timezone
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model,SoftDeletes
from pyweb.scout_sqlite_model_search import SQLiteModelSearch
from pyweb.scout_sqlite_fts import SQLiteSearch

class Article(Model,SoftDeletes):
    __tablename__="dec26v_filled_search_articles"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[str]
    title:Mapped[str]

@pytest.fixture
def service(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"app.db"))
    Article.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([Article(id=i,owner="a" if i in (3,5,7) else "b",title=str(i),deleted_at=datetime.now(timezone.utc) if i==5 else None) for i in range(1,8)])
    path=tmp_path/"index.db"
    conn=sqlite3.connect(path)
    try:
        try:SQLiteSearch(conn).install()
        except sqlite3.OperationalError as e:
            if "no such module" in str(e):pytest.skip("FTS5 unavailable")
            raise
        SQLiteSearch(conn).index_many([(str(i),"common","common") for i in range(1,9)])
        conn.commit()
    finally:conn.close()
    yield SQLiteModelSearch(db,Article,lambda:sqlite3.connect(path),scope=lambda a,m,s:m.owner==a,
        project=lambda row:{"id":row.id,"title":row.title},authorize=lambda a:a=="a")
    db.dispose()

def test_filled_page(service):
    r=service.filled_page("a","common",limit=2,batch_size=2)
    assert r["items"]==[{"id":3,"title":"3"},{"id":7,"title":"7"}]

def test_consumed_offset(service):
    r=service.filled_page("a","common",limit=1)
    assert r["next_offset"]==3
    assert service.filled_page("a","common",limit=1,offset=3)["items"]==[{"id":7,"title":"7"}]

def test_budget(service):
    r=service.filled_page("a","common",limit=1,scan_budget=2)
    assert r["items"]==[] and r["next_offset"]==2

def test_terminal(service):
    r=service.filled_page("a","common",limit=10)
    assert r["returned"]==2 and r["next_offset"] is None

def test_no_match(service):
    assert service.filled_page("a","absent")["next_offset"] is None

def test_authorization_before_connection(service):
    service.connection_factory=lambda:pytest.fail("Unauthorized connection")
    with pytest.raises(PermissionError):service.filled_page("b","common")

def test_validation(service):
    with pytest.raises(ValueError):service.filled_page("a","common",limit=5,scan_budget=4)

def test_filled_route(service):
    app=FastAPI();app.include_router(service.router(lambda:"a",fill=True,batch_size=2))
    r=TestClient(app).get("/search",params={"q":"common","limit":2})
    assert r.status_code==200 and r.json()["returned"]==2
    assert r.headers["cache-control"]=="private, no-store"

def test_invalid_query_http(service):
    app=FastAPI();app.include_router(service.router(lambda:"a"))
    r=TestClient(app).get("/search",params={"q":" "})
    assert r.status_code==422

def test_provider_error_private(service):
    def fail():raise sqlite3.OperationalError("private path")
    service.connection_factory=fail
    app=FastAPI();app.include_router(service.router(lambda:"a",fill=True))
    r=TestClient(app).get("/search",params={"q":"common"})
    assert r.status_code==502 and "private path" not in r.text

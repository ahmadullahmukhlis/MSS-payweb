import sqlite3
from datetime import datetime, timezone
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model, SoftDeletes
from pyweb.scout_sqlite_fts import SQLiteSearch
from pyweb.scout_sqlite_model_search import SQLiteModelSearch


class Article(Model, SoftDeletes):
    __tablename__ = "dec26m_fts_articles"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(100))


@pytest.fixture
def service(tmp_path):
    db = Database("sqlite://")
    Model.metadata.create_all(db.engine, tables=[Article.__table__])
    with db.transaction() as session:
        session.add_all([Article(id=1, owner="a", title="Current"),
                         Article(id=2, owner="b", title="Private"),
                         Article(id=3, owner="a", title="Deleted", deleted_at=datetime.now(timezone.utc))])
    path = tmp_path/"search.db"
    with sqlite3.connect(path) as conn:
        engine = SQLiteSearch(conn)
        try:engine.install()
        except sqlite3.OperationalError as exc:
            if "no such module" in str(exc):pytest.skip("FTS5 unavailable")
            raise
        engine.index_many([(str(i), "common", "common") for i in range(1, 5)])
    yield SQLiteModelSearch(db, Article, lambda: sqlite3.connect(path),
        scope=lambda actor, model, session: model.owner == actor,
        project=lambda row: {"id": row.id, "title": row.title}, authorize=lambda actor: actor == "a")
    db.dispose()


def test_authoritative_projection(service):
    assert service.page("a", "common")["items"] == [{"id": 1, "title": "Current"}]


def test_denied(service):
    with pytest.raises(PermissionError):service.page("b", "common")


def test_missing_index_candidate(service):
    assert service.page("a", "common", offset=3, limit=1)["items"] == []


def test_soft_delete(service):
    assert service.page("a", "common", offset=2, limit=1)["items"] == []


def test_cross_owner(service):
    assert service.page("a", "common", offset=1, limit=1)["items"] == []


def test_sparse_page_continuation(service):
    page = service.page("a", "common", offset=1, limit=1)
    assert page["returned"] == 0 and page["next_offset"] == 2


def test_empty_page(service):
    assert service.page("a", "missing")["next_offset"] is None


def test_invalid_query(service):
    with pytest.raises(ValueError):service.page("a", " ")


def test_invalid_page(service):
    with pytest.raises(ValueError):service.page("a", "common", limit=101)


def test_private_http(service):
    app = FastAPI()
    app.include_router(service.router(lambda: "a"))
    client = TestClient(app)
    response = client.get("/search?q=common")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "private, no-store"
    assert response.json()["items"] == [{"id": 1, "title": "Current"}]

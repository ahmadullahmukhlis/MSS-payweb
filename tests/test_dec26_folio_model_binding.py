from datetime import datetime, timezone
import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model, SoftDeletes
from pyweb.folio_binding import slug_parameter, strict_bound_pages
from pyweb.folio_model_binding import ModelBinding


class PageRecord(Model, SoftDeletes):
    __tablename__ = "dec26m_folio_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner: Mapped[str] = mapped_column(String(20))
    slug: Mapped[str] = mapped_column(String(80))
    title: Mapped[str] = mapped_column(String(100))
    secret: Mapped[str] = mapped_column(String(100), default="private")


@pytest.fixture
def db():
    db = Database("sqlite://")
    Model.metadata.create_all(db.engine, tables=[PageRecord.__table__])
    with db.transaction() as s:
        s.add_all([PageRecord(id=1, owner="a", slug="hello", title="Hello"),
                   PageRecord(id=2, owner="b", slug="private", title="Private"),
                   PageRecord(id=3, owner="a", slug="deleted", title="Deleted",
                              deleted_at=datetime.now(timezone.utc)),
                   PageRecord(id=4, owner="a", slug="duplicate", title="One"),
                   PageRecord(id=5, owner="a", slug="duplicate", title="Two")])
    yield db
    db.dispose()


def binding(db, **options):
    return ModelBinding(db, PageRecord, **{"scope": lambda r,m,s:m.owner=="a",
        "authorize":lambda r,row:True, "fields":["id","title"], **options})


def test_primary_key(db):
    assert binding(db)(None,"1")=={"id":1,"title":"Hello"}


def test_canonical_identity(db):
    with pytest.raises(HTTPException):binding(db)(None,"01")


def test_scope(db):
    with pytest.raises(HTTPException) as e:binding(db)(None,"2")
    assert e.value.status_code==404


def test_deleted(db):
    with pytest.raises(HTTPException):binding(db)(None,"3")


def test_explicit_deleted_policy(db):
    assert binding(db,include_deleted=True)(None,"3")["id"]==3


def test_row_policy(db):
    with pytest.raises(HTTPException):binding(db,authorize=lambda *a:False)(None,"1")


def test_slug_binding(db):
    assert binding(db,key="slug",parse=slug_parameter)(None,"hello")["id"]==1


def test_duplicate_slug(db):
    with pytest.raises(HTTPException):binding(db,key="slug",parse=slug_parameter)(None,"duplicate")


def test_hidden_projection(db):
    with pytest.raises(ValueError):binding(db,fields=["secret"])


def test_folio_route(db,tmp_path):
    (tmp_path/"[record].html").write_text("{{ bound.record.title }}")
    app=FastAPI()
    app.include_router(strict_bound_pages(tmp_path,authorize=lambda *a:True,
        bindings={"pages.[record]":{"record":binding(db)}},require_all=True))
    client=TestClient(app)
    assert client.get("/1").text=="Hello"
    response=client.get("/2")
    assert response.status_code==404 and response.headers["cache-control"]=="no-store"

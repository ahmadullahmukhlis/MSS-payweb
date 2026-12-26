import asyncio
from datetime import datetime, timezone
import pytest
from sqlalchemy import String, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model, SoftDeletes
from pyweb.remote_select_model import ModelOptions


class Option(Model, SoftDeletes):
    __tablename__ = "dec26k_model_options"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner: Mapped[str] = mapped_column(String(20))
    name: Mapped[str] = mapped_column(String(100))
    code: Mapped[str] = mapped_column(String(100))
    disabled: Mapped[bool] = mapped_column(Boolean, default=False)
    secret: Mapped[str] = mapped_column(String(100), default="private")


@pytest.fixture
def db():
    database = Database("sqlite://")
    Model.metadata.create_all(database.engine, tables=[Option.__table__])
    with database.transaction() as session:
        session.add_all([
            Option(id=1, owner="a", name="Alpha", code="A"),
            Option(id=2, owner="a", name="Alpha", code="B", disabled=True),
            Option(id=3, owner="b", name="Confidential", code="C"),
            Option(id=4, owner="a", name="100% literal", code="D"),
            Option(id=5, owner="a", name="Deleted", code="E", deleted_at=datetime.now(timezone.utc)),
        ])
    yield database
    database.dispose()


def source(db, **options):
    return ModelOptions(db, Option, label="name", scope=lambda actor, model, session: model.owner == actor,
                        authorize=lambda actor: actor == "a", disabled="disabled", **options).service


def run(coro):
    return asyncio.run(coro)


def test_scope_and_soft_delete(db):
    data = run(source(db).search_options("a"))
    assert {row["id"] for row in data["items"]} == {"1", "2", "4"}


def test_search_literal_wildcards(db):
    assert [r["id"] for r in run(source(db).search_options("a", query="%"))["items"]] == ["4"]


def test_secondary_search_field(db):
    assert [r["id"] for r in run(source(db, search_fields=["code"]).search_options("a", query="B"))["items"]] == ["2"]


def test_stable_pagination(db):
    p = source(db)
    assert run(p.search_options("a", query="Alpha", limit=1))["next_offset"] == 1
    assert run(p.search_options("a", query="Alpha", limit=1, offset=1))["items"][0]["id"] == "2"


def test_hydration_order(db):
    data = run(source(db).selected_options("a", ["2", "3", "1"]))
    assert [r["id"] for r in data["items"]] == ["2", "1"]
    assert data["items"][0]["disabled"] is True


def test_strict_id(db):
    with pytest.raises(ValueError):
        run(source(db).selected_options("a", ["01"]))


def test_authorization(db):
    with pytest.raises(PermissionError):
        run(source(db).search_options("b"))


def test_hidden_columns(db):
    with pytest.raises(ValueError):
        source(db, search_fields=["secret"])


def test_descending(db):
    assert run(source(db, descending=True).search_options("a"))["items"][0]["id"] == "1"


def test_revalidation(db):
    with pytest.raises(ValueError):
        run(source(db).validate_selection("a", ["2"]))

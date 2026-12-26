from datetime import date, datetime, time
import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class Example(EloquentModel):
    __tablename__ = "eloquent_null_boolean_examples"
    __fillable__ = ("name", "score", "threshold", "note", "extra", "active", "occurred")
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    score: Mapped[int]
    threshold: Mapped[int]
    note: Mapped[str | None]
    extra: Mapped[str | None]
    active: Mapped[bool]
    occurred: Mapped[datetime]


def names(query):
    return sorted(row.name for row in query.get())


def test_model_entrypoints():
    db = Database("sqlite:///:memory:")
    Model.metadata.create_all(db.engine, tables=[Example.__table__])
    try:
        with Eloquent.transaction(db):
            Example.create(name="a", score=10, threshold=15, note=None, extra=None, active=True, occurred=datetime(2025, 1, 2, 9))
            Example.create(name="b", score=20, threshold=15, note="", extra=None, active=False, occurred=datetime(2025, 2, 3, 10))
            Example.create(name="c", score=30, threshold=15, note="text", extra="x", active=True, occurred=datetime(2026, 1, 2, 9))
            assert names(Example.where_null_all(["note", "extra"])) == ["a"]
            assert names(Example.where_null_any(["note", "extra"])) == ["a", "b"]
            assert names(Example.where_not_null_all(["note", "extra"])) == ["c"]
            assert names(Example.where_not_null_any(["note", "extra"])) == ["b", "c"]
            assert names(Example.where_true("active")) == ["a", "c"]
            assert names(Example.where_false("active")) == ["b"]
            assert names(Example.where_empty_string("note")) == ["b"]
            assert names(Example.where_not_empty_string("note")) == ["c"]
            assert names(Example.where_length_between("note", 1, 4)) == ["c"]
            assert names(Example.where_column("score", ">", "threshold")) == ["b", "c"]
    finally:
        db.dispose()

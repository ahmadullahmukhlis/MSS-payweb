from datetime import date, datetime, time
import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class Example(EloquentModel):
    __tablename__ = "eloquent_temporal_conditional_examples"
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
            assert names(Example.where_date("occurred", date(2025, 1, 2))) == ["a"]
            assert names(Example.where_year("occurred", 2025)) == ["a", "b"]
            assert names(Example.where_month("occurred", 1)) == ["a", "c"]
            assert names(Example.where_day("occurred", 2)) == ["a", "c"]
            assert names(Example.where_time("occurred", time(9))) == ["a", "c"]
            assert names(Example.where_any(Example.score == 10, Example.score == 30)) == ["a", "c"]
            assert names(Example.where_all(Example.score >= 20, Example.active == True)) == ["c"]
            assert names(Example.where_none(Example.score == 10, Example.score == 30)) == ["b"]
            assert names(Example.when(True, lambda q: q.where("score", 20))) == ["b"]
            assert names(Example.unless(True, lambda q: q.where("score", 20))) == ["a", "b", "c"]
    finally:
        db.dispose()

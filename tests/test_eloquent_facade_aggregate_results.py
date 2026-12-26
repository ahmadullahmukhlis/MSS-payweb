from datetime import date, datetime, time
import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class Example(EloquentModel):
    __tablename__ = "eloquent_aggregate_results_examples"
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
            assert Example.aggregate("score", "sum") == 60
            assert Example.aggregate_or("score", "sum", 0) == 60
            assert Example.count_distinct_rows(["active"]) == 2
            assert Example.group_count("active") == {True: 2, False: 1}
            assert Example.group_aggregate("active", "score", "sum") == {True: 40, False: 20}
            assert Example.aggregate_many({"total": ("score", "sum")}) == {"total": 60}
            assert Example.column_span("score") == (10, 30)
            assert Example.value_or_fail("score") in (10, 20, 30)
            assert Example.first_or_fail().name in ("a", "b", "c")
            with pytest.raises(Exception):
                Example.sole_value("score")
    finally:
        db.dispose()

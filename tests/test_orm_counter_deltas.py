import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb.orm_counter_deltas import counter_deltas


class AuditCounterDeltas(Model):
    __tablename__ = "test_orm_counter_deltas"
    __hidden__ = ("private",)
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int]
    b: Mapped[int]
    private: Mapped[int] = mapped_column(default=0)


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    AuditCounterDeltas.__table__.create(db.engine)
    with db.transaction() as session:
        for a, b in [(1, 2), (2, 4), (5, 1), (6, 4)]:
            AuditCounterDeltas.create(session, a=a, b=b)
        AuditCounterDeltas.create(session, a=999, b=999, private=1)
        yield AuditCounterDeltas.query(session).where("private", 0).order_by("id")
    db.engine.dispose()


def test_results(scoped):
    result = counter_deltas(scoped, "a", "b")
    assert result["resets"] == [5]
    assert result["rates"] == [(2, 2), (5, 1/3), (6, 3)]
    assert result["gaps"] == [(2, 5)]
    assert result["runs"] == [[1, 2, 2], [5, 6, 4]]
    assert result["cumulative"][-1] == (6, 6)
    with pytest.raises(ValueError):
        counter_deltas(scoped, "b", "a")


def test_projection_limits(scoped):
    with pytest.raises(ValueError, match="Projection exceeds"):
        counter_deltas(scoped, "a", "b", max_rows=1)
    with pytest.raises(ValueError, match="Invalid projection"):
        counter_deltas(scoped, "private", "b")

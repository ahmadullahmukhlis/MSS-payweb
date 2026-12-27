import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_interval_predicates as filters


class FilterIntervalPredicates(Model):
    __tablename__ = "test_orm_interval_predicates"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterIntervalPredicates.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, 4), (2, 6), (4, None), (5, 6), (7, 7)]:
                FilterIntervalPredicates.create(session, a=a, b=b, tenant=tenant)
        yield FilterIntervalPredicates.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_active_at(scoped):
    filtered = filters.active_at(scoped, "a", "b", 4)
    assert [row.id for row in filtered.get()] == [2, 3]
    assert len(scoped.get()) == 5


def test_covers(scoped):
    filtered = filters.covers(scoped, "a", "b", 3, 6)
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 5


def test_contained(scoped):
    filtered = filters.contained(scoped, "a", "b", 2, 6)
    assert [row.id for row in filtered.get()] == [2, 4]
    assert len(scoped.get()) == 5


def test_adjacent(scoped):
    filtered = filters.adjacent(scoped, "a", "b", 4, 5)
    assert [row.id for row in filtered.get()] == [1, 4]
    assert len(scoped.get()) == 5


def test_invalid_period(scoped):
    filtered = filters.invalid_period(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [5]
    assert len(scoped.get()) == 5


def test_invalid(scoped):
    with pytest.raises(ValueError):
        filters.covers(scoped, "a", "b", 2, 1)

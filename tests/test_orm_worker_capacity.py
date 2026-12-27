import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_worker_capacity as filters


class FilterWorkerCapacity(Model):
    __tablename__ = "test_orm_worker_capacity"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterWorkerCapacity.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(0, 0), (2, 0), (3, 5), (5, 5), (7, 5), (0, 3)]:
                FilterWorkerCapacity.create(session, a=a, b=b, tenant=tenant)
        yield FilterWorkerCapacity.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_assignable(scoped):
    filtered = filters.assignable(scoped, "a", "b", 2)
    assert [row.id for row in filtered.get()] == [3, 6]
    assert len(scoped.get()) == 6


def test_draining(scoped):
    filtered = filters.draining(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 6


def test_overloaded(scoped):
    filtered = filters.overloaded(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [5]
    assert len(scoped.get()) == 6


def test_best_fit(scoped):
    filtered = filters.best_fit(scoped, "a", "b", 2)
    assert [row.id for row in filtered.get()] == [3, 6]
    assert len(scoped.get()) == 6


def test_saturated(scoped):
    filtered = filters.saturated(scoped, "a", "b", 0.8)
    assert [row.id for row in filtered.get()] == [4]
    assert len(scoped.get()) == 6


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.assignable(scoped, "unknown", "b", 2)

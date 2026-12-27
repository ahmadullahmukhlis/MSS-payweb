import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_queue_reservations as filters


class FilterQueueReservations(Model):
    __tablename__ = "test_orm_queue_reservations"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterQueueReservations.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, None), (8, 9), (12, None), (1, 3), (11, 9)]:
                FilterQueueReservations.create(session, a=a, b=b, tenant=tenant)
        yield FilterQueueReservations.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_runnable(scoped):
    filtered = filters.runnable(scoped, "a", "b", 10, 5)
    assert [row.id for row in filtered.get()] == [1, 4]
    assert len(scoped.get()) == 5


def test_stalled(scoped):
    filtered = filters.stalled(scoped, "a", "b", 10, 5)
    assert [row.id for row in filtered.get()] == [4]
    assert len(scoped.get()) == 5


def test_delayed(scoped):
    filtered = filters.delayed(scoped, "a", "b", 10)
    assert [row.id for row in filtered.get()] == [3]
    assert len(scoped.get()) == 5


def test_clock_errors(scoped):
    filtered = filters.clock_errors(scoped, "a", "b", 10)
    assert [row.id for row in filtered.get()] == [5]
    assert len(scoped.get()) == 5


def test_upcoming(scoped):
    filtered = filters.upcoming(scoped, "a", "b", 10, 4, 5)
    assert [row.id for row in filtered.get()] == [2, 3]
    assert len(scoped.get()) == 5


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.runnable(scoped, "unknown", "b", 10, 5)

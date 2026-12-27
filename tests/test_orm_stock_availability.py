import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_stock_availability as filters


class FilterStockAvailability(Model):
    __tablename__ = "test_orm_stock_availability"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterStockAvailability.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(10, 2), (10, 9), (2, 4), (0, 0), (5, 0)]:
                FilterStockAvailability.create(session, a=a, b=b, tenant=tenant)
        yield FilterStockAvailability.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_can_reserve(scoped):
    filtered = filters.can_reserve(scoped, "a", "b", 4, 2)
    assert [row.id for row in filtered.get()] == [1]
    assert len(scoped.get()) == 5


def test_overcommitted(scoped):
    filtered = filters.overcommitted(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [3]
    assert len(scoped.get()) == 5


def test_below_floor(scoped):
    filtered = filters.below_floor(scoped, "a", "b", 2)
    assert [row.id for row in filtered.get()] == [2, 4]
    assert len(scoped.get()) == 5


def test_busy(scoped):
    filtered = filters.busy(scoped, "a", "b", 0.8)
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 5


def test_needs_pack(scoped):
    filtered = filters.needs_pack(scoped, "a", "b", 5, 5)
    assert [row.id for row in filtered.get()] == [3, 4]
    assert len(scoped.get()) == 5


def test_invalid(scoped):
    with pytest.raises(ValueError):
        filters.can_reserve(scoped, "unknown", "b", 4, 2)

import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_bitmask_filters as filters


class FilterBitmaskFilters(Model):
    __tablename__ = "test_orm_bitmask_filters"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterBitmaskFilters.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, 1), (3, 1), (4, 5), (7, 7), (None, 0)]:
                FilterBitmaskFilters.create(session, a=a, b=b, tenant=tenant)
        yield FilterBitmaskFilters.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_all_flags(scoped):
    filtered = filters.all_flags(scoped, "a", 3)
    assert [row.id for row in filtered.get()] == [2, 4]
    assert len(scoped.get()) == 5


def test_no_flags(scoped):
    filtered = filters.no_flags(scoped, "a", 3)
    assert [row.id for row in filtered.get()] == [3]
    assert len(scoped.get()) == 5


def test_unknown_flags(scoped):
    filtered = filters.unknown_flags(scoped, "a", 3)
    assert [row.id for row in filtered.get()] == [3, 4]
    assert len(scoped.get()) == 5


def test_masked_value(scoped):
    filtered = filters.masked_value(scoped, "a", 5, 1)
    assert [row.id for row in filtered.get()] == [1, 2]
    assert len(scoped.get()) == 5


def test_changed_flags(scoped):
    filtered = filters.changed_flags(scoped, "a", "b", 2)
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 5


def test_invalid(scoped):
    with pytest.raises(ValueError):
        filters.masked_value(scoped, "a", 2, 1)

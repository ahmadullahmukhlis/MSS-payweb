import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_cache_freshness as filters


class FilterCacheFreshness(Model):
    __tablename__ = "test_orm_cache_freshness"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterCacheFreshness.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(5, 12), (8, 9), (11, 17), (None, None), (8, 4)]:
                FilterCacheFreshness.create(session, a=a, b=b, tenant=tenant)
        yield FilterCacheFreshness.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_stale_readable(scoped):
    filtered = filters.stale_readable(scoped, "a", "b", 10)
    assert [row.id for row in filtered.get()] == [1]
    assert len(scoped.get()) == 5


def test_must_refresh(scoped):
    filtered = filters.must_refresh(scoped, "a", "b", 10)
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 5


def test_invalid_window(scoped):
    filtered = filters.invalid_window(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [5]
    assert len(scoped.get()) == 5


def test_warm_ahead(scoped):
    filtered = filters.warm_ahead(scoped, "a", "b", 10, 2)
    assert [row.id for row in filtered.get()] == [3]
    assert len(scoped.get()) == 5


def test_permanent(scoped):
    filtered = filters.permanent(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [4]
    assert len(scoped.get()) == 5


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.stale_readable(scoped, "unknown", "b", 10)

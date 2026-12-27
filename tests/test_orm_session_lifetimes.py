import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_session_lifetimes as filters


class FilterSessionLifetimes(Model):
    __tablename__ = "test_orm_session_lifetimes"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterSessionLifetimes.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, 9), (7, 7), (8, 9), (7, 11), (7, None)]:
                FilterSessionLifetimes.create(session, a=a, b=b, tenant=tenant)
        yield FilterSessionLifetimes.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_idle(scoped):
    filtered = filters.idle(scoped, "a", "b", 10, 3)
    assert [row.id for row in filtered.get()] == [2, 5]
    assert len(scoped.get()) == 5


def test_absolute_expiry(scoped):
    filtered = filters.absolute_expiry(scoped, "a", "b", 10, 8)
    assert [row.id for row in filtered.get()] == [1]
    assert len(scoped.get()) == 5


def test_renewable(scoped):
    filtered = filters.renewable(scoped, "a", "b", 10, 3, 8)
    assert [row.id for row in filtered.get()] == [3]
    assert len(scoped.get()) == 5


def test_chronology_error(scoped):
    filtered = filters.chronology_error(scoped, "a", "b", 10)
    assert [row.id for row in filtered.get()] == [4]
    assert len(scoped.get()) == 5


def test_idle_warning(scoped):
    filtered = filters.idle_warning(scoped, "a", "b", 10, 4, 1)
    assert [row.id for row in filtered.get()] == [2, 5]
    assert len(scoped.get()) == 5


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.idle(scoped, "unknown", "b", 10, 3)

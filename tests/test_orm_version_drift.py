import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_version_drift as filters


class FilterVersionDrift(Model):
    __tablename__ = "test_orm_version_drift"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterVersionDrift.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, None), (5, 2), (2, 4), (4, 4), (-1, 2), (5, 4)]:
                FilterVersionDrift.create(session, a=a, b=b, tenant=tenant)
        yield FilterVersionDrift.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_bootstrap(scoped):
    filtered = filters.bootstrap(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [1]
    assert len(scoped.get()) == 6


def test_behind(scoped):
    filtered = filters.behind(scoped, "a", "b", 2)
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 6


def test_ahead(scoped):
    filtered = filters.ahead(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [3]
    assert len(scoped.get()) == 6


def test_corrupt(scoped):
    filtered = filters.corrupt(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [5]
    assert len(scoped.get()) == 6


def test_acceptable(scoped):
    filtered = filters.acceptable(scoped, "a", "b", 1)
    assert [row.id for row in filtered.get()] == [4, 6]
    assert len(scoped.get()) == 6


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.bootstrap(scoped, "unknown", "b")

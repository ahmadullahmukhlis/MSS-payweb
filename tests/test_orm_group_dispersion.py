import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_group_dispersion as filters


class FilterGroupDispersion(Model):
    __tablename__ = "test_orm_group_dispersion"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterGroupDispersion.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, 1), (1, 2), (1, 2), (2, 4), (2, 6), (3, None)]:
                FilterGroupDispersion.create(session, a=a, b=b, tenant=tenant)
        yield FilterGroupDispersion.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_span(scoped):
    filtered = filters.span(scoped, "a", "b", 2)
    assert [row.id for row in filtered.get()] == [4, 5]
    assert len(scoped.get()) == 6


def test_mean_band(scoped):
    filtered = filters.mean_band(scoped, "a", "b", 1, 2)
    assert [row.id for row in filtered.get()] == [1, 2, 3]
    assert len(scoped.get()) == 6


def test_variance_above(scoped):
    filtered = filters.variance_above(scoped, "a", "b", 0.5)
    assert [row.id for row in filtered.get()] == [4, 5]
    assert len(scoped.get()) == 6


def test_upper_skew(scoped):
    filtered = filters.upper_skew(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == []
    assert len(scoped.get()) == 6


def test_dominant_max(scoped):
    filtered = filters.dominant_max(scoped, "a", "b", 0.5)
    assert [row.id for row in filtered.get()] == [4, 5]
    assert len(scoped.get()) == 6


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.span(scoped, "unknown", "b", 2)

import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_numeric_tolerance as filters


class FilterNumericTolerance(Model):
    __tablename__ = "test_orm_numeric_tolerance"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[float | None]
    b: Mapped[float | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterNumericTolerance.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(10, 11), (100, 105), (0, 0), (-2, 3), (None, 4)]:
                FilterNumericTolerance.create(session, a=a, b=b, tenant=tenant)
        yield FilterNumericTolerance.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_within_error(scoped):
    filtered = filters.within_error(scoped, "a", "b", 1)
    assert [row.id for row in filtered.get()] == [1, 3]
    assert len(scoped.get()) == 5


def test_relative_error(scoped):
    filtered = filters.relative_error(scoped, "a", "b", 0.05)
    assert [row.id for row in filtered.get()] == [2, 3]
    assert len(scoped.get()) == 5


def test_ratio_band(scoped):
    filtered = filters.ratio_band(scoped, "a", "b", 0.9, 1)
    assert [row.id for row in filtered.get()] == [1, 2]
    assert len(scoped.get()) == 5


def test_signed_deviation(scoped):
    filtered = filters.signed_deviation(scoped, "a", "b", -5, -2)
    assert [row.id for row in filtered.get()] == [2, 4]
    assert len(scoped.get()) == 5


def test_opposite_signs(scoped):
    filtered = filters.opposite_signs(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [4]
    assert len(scoped.get()) == 5


def test_invalid(scoped):
    with pytest.raises(ValueError):
        filters.relative_error(scoped, "a", "b", -1)

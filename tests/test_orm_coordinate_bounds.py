import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_coordinate_bounds as filters


class FilterCoordinateBounds(Model):
    __tablename__ = "test_orm_coordinate_bounds"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[float | None]
    b: Mapped[float | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterCoordinateBounds.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(10, 179), (-10, -179), (0, 0), (91, 10), (None, 5)]:
                FilterCoordinateBounds.create(session, a=a, b=b, tenant=tenant)
        yield FilterCoordinateBounds.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_invalid_coordinates(scoped):
    filtered = filters.invalid(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [4, 5]
    assert len(scoped.get()) == 5


def test_bounding_box(scoped):
    filtered = filters.bounding_box(scoped, "a", "b", -15, 170, 15, -170)
    assert [row.id for row in filtered.get()] == [1, 2]
    assert len(scoped.get()) == 5


def test_latitude_band(scoped):
    filtered = filters.latitude_band(scoped, "a", "b", 10, 1)
    assert [row.id for row in filtered.get()] == [1]
    assert len(scoped.get()) == 5


def test_near_meridian(scoped):
    filtered = filters.near_meridian(scoped, "a", "b", 180, 2)
    assert [row.id for row in filtered.get()] == [1, 2]
    assert len(scoped.get()) == 5


def test_quadrant(scoped):
    filtered = filters.quadrant(scoped, "a", "b", False, False)
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 5


def test_invalid(scoped):
    with pytest.raises(ValueError):
        filters.invalid(scoped, "unknown", "b")

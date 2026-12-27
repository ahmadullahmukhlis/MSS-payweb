import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_window_turning_points as filters


class FilterWindowTurningPoints(Model):
    __tablename__ = "test_orm_window_turning_points"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterWindowTurningPoints.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, 2), (1, 4), (1, 4), (1, 1), (2, 5), (2, 8), (2, 1), (2, 3)]:
                FilterWindowTurningPoints.create(session, a=a, b=b, tenant=tenant)
        yield FilterWindowTurningPoints.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_peak(scoped):
    filtered = filters.peak(scoped, "a", "b", "id")
    assert [row.position for row in scoped.session.execute(filtered)] == [6]
    assert len(scoped.get()) == 8


def test_trough(scoped):
    filtered = filters.trough(scoped, "a", "b", "id")
    assert [row.position for row in scoped.session.execute(filtered)] == [7]
    assert len(scoped.get()) == 8


def test_plateau_start(scoped):
    filtered = filters.plateau_start(scoped, "a", "b", "id")
    assert [row.position for row in scoped.session.execute(filtered)] == [2]
    assert len(scoped.get()) == 8


def test_plateau_end(scoped):
    filtered = filters.plateau_end(scoped, "a", "b", "id")
    assert [row.position for row in scoped.session.execute(filtered)] == [3]
    assert len(scoped.get()) == 8


def test_spike(scoped):
    filtered = filters.spike(scoped, "a", "b", "id", 2)
    assert [row.position for row in scoped.session.execute(filtered)] == [6]
    assert len(scoped.get()) == 8


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.peak(scoped, "a", "b", "a")

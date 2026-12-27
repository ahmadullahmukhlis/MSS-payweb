import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_window_running_exposure as filters


class FilterWindowRunningExposure(Model):
    __tablename__ = "test_orm_window_running_exposure"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterWindowRunningExposure.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, 2), (1, 4), (1, -8), (1, 3), (2, 5), (2, -6)]:
                FilterWindowRunningExposure.create(session, a=a, b=b, tenant=tenant)
        yield FilterWindowRunningExposure.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_first_excess(scoped):
    filtered = filters.first_excess(scoped, "a", "b", "id", 4)
    assert [row.position for row in scoped.session.execute(filtered)] == [2, 5]
    assert len(scoped.get()) == 6


def test_overdrawn(scoped):
    filtered = filters.overdrawn(scoped, "a", "b", "id")
    assert [row.position for row in scoped.session.execute(filtered)] == [3, 6]
    assert len(scoped.get()) == 6


def test_recovered(scoped):
    filtered = filters.recovered(scoped, "a", "b", "id")
    assert [row.position for row in scoped.session.execute(filtered)] == [4]
    assert len(scoped.get()) == 6


def test_gross_excess(scoped):
    filtered = filters.gross_excess(scoped, "a", "b", "id", 10)
    assert [row.position for row in scoped.session.execute(filtered)] == [3, 4, 6]
    assert len(scoped.get()) == 6


def test_net_target(scoped):
    filtered = filters.net_target(scoped, "a", "b", "id", 5)
    assert [row.position for row in scoped.session.execute(filtered)] == [2, 5]
    assert len(scoped.get()) == 6


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.first_excess(scoped, "a", "b", "a", 4)

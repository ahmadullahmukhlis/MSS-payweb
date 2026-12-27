import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_window_group_share as filters


class FilterWindowGroupShare(Model):
    __tablename__ = "test_orm_window_group_share"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterWindowGroupShare.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, 2), (1, 4), (1, 4), (1, 1), (2, 5), (2, 1)]:
                FilterWindowGroupShare.create(session, a=a, b=b, tenant=tenant)
        yield FilterWindowGroupShare.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_minimum_share(scoped):
    filtered = filters.minimum_share(scoped, "a", "b", "id", 0.35)
    assert [row.position for row in scoped.session.execute(filtered)] == [2, 3, 5]
    assert len(scoped.get()) == 6


def test_pareto_prefix(scoped):
    filtered = filters.pareto_prefix(scoped, "a", "b", "id", 0.5)
    assert [row.position for row in scoped.session.execute(filtered)] == [2, 3, 5]
    assert len(scoped.get()) == 6


def test_dominates(scoped):
    filtered = filters.dominates(scoped, "a", "b", "id")
    assert [row.position for row in scoped.session.execute(filtered)] == [5]
    assert len(scoped.get()) == 6


def test_remaining_under(scoped):
    filtered = filters.remaining_under(scoped, "a", "b", "id", 2)
    assert [row.position for row in scoped.session.execute(filtered)] == [3, 4, 5, 6]
    assert len(scoped.get()) == 6


def test_beats_peers(scoped):
    filtered = filters.beats_peers(scoped, "a", "b", "id", 2)
    assert [row.position for row in scoped.session.execute(filtered)] == [5]
    assert len(scoped.get()) == 6


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.minimum_share(scoped, "a", "b", "a", 0.35)

import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_group_quorums as filters


class FilterGroupQuorums(Model):
    __tablename__ = "test_orm_group_quorums"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterGroupQuorums.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, 1), (1, 2), (1, 2), (2, 4), (2, 6), (3, None)]:
                FilterGroupQuorums.create(session, a=a, b=b, tenant=tenant)
        yield FilterGroupQuorums.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_majority(scoped):
    filtered = filters.majority(scoped, "a", "b", 2)
    assert [row.id for row in filtered.get()] == [1, 2, 3]
    assert len(scoped.get()) == 6


def test_unanimous(scoped):
    filtered = filters.unanimous(scoped, "a", "b", 4)
    assert [row.id for row in filtered.get()] == []
    assert len(scoped.get()) == 6


def test_tie(scoped):
    filtered = filters.tie(scoped, "a", "b", 4, 6)
    assert [row.id for row in filtered.get()] == [4, 5]
    assert len(scoped.get()) == 6


def test_quorum(scoped):
    filtered = filters.quorum(scoped, "a", "b", 2, 0.75)
    assert [row.id for row in filtered.get()] == [1, 2, 3, 4, 5]
    assert len(scoped.get()) == 6


def test_veto(scoped):
    filtered = filters.veto(scoped, "a", "b", 2, 2)
    assert [row.id for row in filtered.get()] == [1, 2, 3]
    assert len(scoped.get()) == 6


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.majority(scoped, "unknown", "b", 2)

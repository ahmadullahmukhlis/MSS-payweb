import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_composite_membership as filters


class FilterCompositeMembership(Model):
    __tablename__ = "test_orm_composite_membership"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterCompositeMembership.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, 2), (1, 3), (2, 3), (None, 3), (None, None)]:
                FilterCompositeMembership.create(session, a=a, b=b, tenant=tenant)
        yield FilterCompositeMembership.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_include_pairs(scoped):
    filtered = filters.include_pairs(scoped, "a", "b", [(1, 2), (None, 3)])
    assert [row.id for row in filtered.get()] == [1, 4]
    assert len(scoped.get()) == 5


def test_exclude_pairs(scoped):
    filtered = filters.exclude_pairs(scoped, "a", "b", [(1, 3), (None, None)])
    assert [row.id for row in filtered.get()] == [1, 3, 4]
    assert len(scoped.get()) == 5


def test_undirected_pairs(scoped):
    filtered = filters.undirected_pairs(scoped, "a", "b", [(3, 1), (2, 3)])
    assert [row.id for row in filtered.get()] == [2, 3]
    assert len(scoped.get()) == 5


def test_partial_keys(scoped):
    filtered = filters.partial_keys(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [4]
    assert len(scoped.get()) == 5


def test_split_matches(scoped):
    filtered = filters.split_matches(scoped, "a", "b", [(1, 2), (2, 3)])
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 5


def test_invalid(scoped):
    with pytest.raises(ValueError):
        filters.include_pairs(scoped, "a", "b", [(1,)])

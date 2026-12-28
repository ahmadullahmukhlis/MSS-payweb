import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_group_completeness as filters


class FilterGroupCompleteness(Model):
    __tablename__ = "test_orm_group_completeness"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterGroupCompleteness.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, 1), (1, 2), (1, 2), (2, 4), (2, 6), (3, None), (4, 1), (4, None)]:
                FilterGroupCompleteness.create(session, a=a, b=b, tenant=tenant)
        yield FilterGroupCompleteness.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_complete(scoped):
    filtered = filters.complete(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [1, 2, 3, 4, 5]
    assert len(scoped.get()) == 8


def test_empty(scoped):
    filtered = filters.empty(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [6]
    assert len(scoped.get()) == 8


def test_sparse(scoped):
    filtered = filters.sparse(scoped, "a", "b", 0.8)
    assert [row.id for row in filtered.get()] == [6, 7, 8]
    assert len(scoped.get()) == 8


def test_mixed(scoped):
    filtered = filters.mixed(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [7, 8]
    assert len(scoped.get()) == 8


def test_observed(scoped):
    filtered = filters.observed(scoped, "a", "b", 3)
    assert [row.id for row in filtered.get()] == [1, 2, 3]
    assert len(scoped.get()) == 8


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.complete(scoped, "unknown", "b")

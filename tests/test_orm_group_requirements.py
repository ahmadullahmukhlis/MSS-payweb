import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_group_requirements as filters


class FilterGroupRequirements(Model):
    __tablename__ = "test_orm_group_requirements"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterGroupRequirements.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, 1), (1, 2), (1, 2), (2, 4), (2, 6), (3, None)]:
                FilterGroupRequirements.create(session, a=a, b=b, tenant=tenant)
        yield FilterGroupRequirements.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_includes_all(scoped):
    filtered = filters.includes_all(scoped, "a", "b", [1, 2])
    assert [row.id for row in filtered.get()] == [1, 2, 3]
    assert len(scoped.get()) == 6


def test_excludes_all(scoped):
    filtered = filters.excludes_all(scoped, "a", "b", [1, 6])
    assert [row.id for row in filtered.get()] == [6]
    assert len(scoped.get()) == 6


def test_exact_inventory(scoped):
    filtered = filters.exact_inventory(scoped, "a", "b", [4, 6])
    assert [row.id for row in filtered.get()] == [4, 5]
    assert len(scoped.get()) == 6


def test_missing_any(scoped):
    filtered = filters.missing_any(scoped, "a", "b", [1, 2])
    assert [row.id for row in filtered.get()] == [4, 5, 6]
    assert len(scoped.get()) == 6


def test_exactly_one(scoped):
    filtered = filters.exactly_one(scoped, "a", "b", [1, 2, 4])
    assert [row.id for row in filtered.get()] == [4, 5]
    assert len(scoped.get()) == 6


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.includes_all(scoped, "unknown", "b", [1, 2])

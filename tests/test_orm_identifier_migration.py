import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_identifier_migration as filters


class FilterIdentifierMigration(Model):
    __tablename__ = "test_orm_identifier_migration"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterIdentifierMigration.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, 2), (1, 3), (2, 1), (3, 1), (4, None), (1, 2)]:
                FilterIdentifierMigration.create(session, a=a, b=b, tenant=tenant)
        yield FilterIdentifierMigration.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_lost(scoped):
    filtered = filters.lost(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [5]
    assert len(scoped.get()) == 6


def test_merged(scoped):
    filtered = filters.merged(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [3, 4]
    assert len(scoped.get()) == 6


def test_split(scoped):
    filtered = filters.split(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [1, 2, 6]
    assert len(scoped.get()) == 6


def test_swapped(scoped):
    filtered = filters.swapped(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [1, 2, 3, 4, 6]
    assert len(scoped.get()) == 6


def test_duplicates(scoped):
    filtered = filters.duplicates(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [1, 6]
    assert len(scoped.get()) == 6


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.lost(scoped, "unknown", "b")

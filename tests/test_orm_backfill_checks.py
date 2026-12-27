import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_backfill_checks as filters


class FilterBackfillChecks(Model):
    __tablename__ = "test_orm_backfill_checks"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[str | None]
    b: Mapped[str | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterBackfillChecks.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [("ABC", "abc"), ("x", None), (None, "orphan"), ("x", ""), ("ok", "ok")]:
                FilterBackfillChecks.create(session, a=a, b=b, tenant=tenant)
        yield FilterBackfillChecks.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_pending(scoped):
    filtered = filters.pending(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 5


def test_conflicts(scoped):
    filtered = filters.conflicts(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [4]
    assert len(scoped.get()) == 5


def test_orphaned(scoped):
    filtered = filters.orphaned(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [3]
    assert len(scoped.get()) == 5


def test_default_collision(scoped):
    filtered = filters.default_collision(scoped, "a", "b", "")
    assert [row.id for row in filtered.get()] == [4]
    assert len(scoped.get()) == 5


def test_normalization_only(scoped):
    filtered = filters.normalization_only(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [1]
    assert len(scoped.get()) == 5


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.pending(scoped, "unknown", "b")

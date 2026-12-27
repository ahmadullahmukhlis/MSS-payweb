import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_null_fallbacks as filters


class FilterNullFallbacks(Model):
    __tablename__ = "test_orm_null_fallbacks"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterNullFallbacks.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, 2), (None, 1), (1, 1), (None, None), (0, 1)]:
                FilterNullFallbacks.create(session, a=a, b=b, tenant=tenant)
        yield FilterNullFallbacks.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_resolved(scoped):
    filtered = filters.resolved(scoped, ["a", "b"], 1)
    assert [row.id for row in filtered.get()] == [1, 2, 3]
    assert len(scoped.get()) == 5


def test_uses_source(scoped):
    filtered = filters.uses_source(scoped, ["a", "b"], "b")
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 5


def test_conflicting(scoped):
    filtered = filters.conflicting(scoped, ["a", "b"])
    assert [row.id for row in filtered.get()] == [1, 5]
    assert len(scoped.get()) == 5


def test_missing_or_default(scoped):
    filtered = filters.missing_or_default(scoped, ["a", "b"], 1)
    assert [row.id for row in filtered.get()] == [2, 3, 4]
    assert len(scoped.get()) == 5


def test_redundant(scoped):
    filtered = filters.redundant(scoped, ["a", "b"])
    assert [row.id for row in filtered.get()] == [3]
    assert len(scoped.get()) == 5


def test_invalid(scoped):
    with pytest.raises(ValueError):
        filters.uses_source(scoped, ["a", "b"], "c")

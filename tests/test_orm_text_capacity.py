import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_text_capacity as filters


class FilterTextCapacity(Model):
    __tablename__ = "test_orm_text_capacity"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[str | None]
    b: Mapped[str | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterTextCapacity.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [("abc", "xyz"), ("abc ", "ab"), ("", "longer"), (None, "x")]:
                FilterTextCapacity.create(session, a=a, b=b, tenant=tenant)
        yield FilterTextCapacity.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_combined_overflow(scoped):
    filtered = filters.combined_overflow(scoped, "a", "b", 6)
    assert [row.id for row in filtered.get()] == [1, 2, 3]
    assert len(scoped.get()) == 4


def test_truncation_collision(scoped):
    filtered = filters.truncation_collision(scoped, "a", "b", 2)
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 4


def test_fallback_overflow(scoped):
    filtered = filters.fallback_overflow(scoped, "a", "b", 4)
    assert [row.id for row in filtered.get()] == [3]
    assert len(scoped.get()) == 4


def test_trim_saves(scoped):
    filtered = filters.trim_saves(scoped, "a", "b", 5)
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 4


def test_ambiguous_separator(scoped):
    filtered = filters.ambiguous_separator(scoped, "a", "b", " ")
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 4


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.combined_overflow(scoped, "unknown", "b", 6)

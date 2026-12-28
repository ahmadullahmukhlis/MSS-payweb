import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_group_sequences as filters


class FilterGroupSequences(Model):
    __tablename__ = "test_orm_group_sequences"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterGroupSequences.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, 1), (1, 2), (1, 2), (2, 4), (2, 6), (3, None)]:
                FilterGroupSequences.create(session, a=a, b=b, tenant=tenant)
        yield FilterGroupSequences.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_contiguous(scoped):
    filtered = filters.contiguous(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [1, 2, 3]
    assert len(scoped.get()) == 6


def test_repeated(scoped):
    filtered = filters.repeated(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [1, 2, 3]
    assert len(scoped.get()) == 6


def test_wrong_origin(scoped):
    filtered = filters.wrong_origin(scoped, "a", "b", 1)
    assert [row.id for row in filtered.get()] == [4, 5, 6]
    assert len(scoped.get()) == 6


def test_exact_span(scoped):
    filtered = filters.exact_span(scoped, "a", "b", 1, 2)
    assert [row.id for row in filtered.get()] == [1, 2, 3]
    assert len(scoped.get()) == 6


def test_missing_over(scoped):
    filtered = filters.missing_over(scoped, "a", "b", 0)
    assert [row.id for row in filtered.get()] == [4, 5]
    assert len(scoped.get()) == 6


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.contiguous(scoped, "unknown", "b")

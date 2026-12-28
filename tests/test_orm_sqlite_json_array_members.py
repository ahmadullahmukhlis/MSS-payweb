import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_sqlite_json_array_members as filters


class FilterSqliteJsonArrayMembers(Model):
    __tablename__ = "test_orm_sqlite_json_array_members"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[str | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterSqliteJsonArrayMembers.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [("[1,2,2]", 0), ("[true,1]", 0), ("[\"1\",null]", 0), ("[]", 0), ("{}", 0), ("bad", 0)]:
                FilterSqliteJsonArrayMembers.create(session, a=a, b=b, tenant=tenant)
        yield FilterSqliteJsonArrayMembers.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_has_scalar(scoped):
    filtered = filters.has_scalar(scoped, "a", 1)
    assert [row.id for row in filtered.get()] == [1, 2]
    assert len(scoped.get()) == 6


def test_contains_all(scoped):
    filtered = filters.contains_all(scoped, "a", [True, 1])
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 6


def test_at_index(scoped):
    filtered = filters.at_index(scoped, "a", 0, "1")
    assert [row.id for row in filtered.get()] == [3]
    assert len(scoped.get()) == 6


def test_repeated(scoped):
    filtered = filters.repeated(scoped, "a", 2)
    assert [row.id for row in filtered.get()] == [1]
    assert len(scoped.get()) == 6


def test_only_kind(scoped):
    filtered = filters.only_kind(scoped, "a", "integer")
    assert [row.id for row in filtered.get()] == [1]
    assert len(scoped.get()) == 6


def test_invalid(scoped):
    with pytest.raises(ValueError):
        filters.has_scalar(scoped, "unknown", 1)

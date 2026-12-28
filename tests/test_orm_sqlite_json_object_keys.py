import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_sqlite_json_object_keys as filters


class FilterSqliteJsonObjectKeys(Model):
    __tablename__ = "test_orm_sqlite_json_object_keys"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[str | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterSqliteJsonObjectKeys.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [("{\"a\":1,\"b\":2}", 0), ("{\"a\":null}", 0), ("{\"c\":1,\"c\":2}", 0), ("{}", 0), ("[]", 0), ("bad", 0)]:
                FilterSqliteJsonObjectKeys.create(session, a=a, b=b, tenant=tenant)
        yield FilterSqliteJsonObjectKeys.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_requires(scoped):
    filtered = filters.requires(scoped, "a", ["a", "b"])
    assert [row.id for row in filtered.get()] == [1]
    assert len(scoped.get()) == 6


def test_unknown_keys(scoped):
    filtered = filters.unknown_keys(scoped, "a", ["a", "b"])
    assert [row.id for row in filtered.get()] == [3]
    assert len(scoped.get()) == 6


def test_explicit_null(scoped):
    filtered = filters.explicit_null(scoped, "a", "a")
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 6


def test_absent(scoped):
    filtered = filters.absent(scoped, "a", "a")
    assert [row.id for row in filtered.get()] == [3, 4]
    assert len(scoped.get()) == 6


def test_duplicate_keys(scoped):
    filtered = filters.duplicate_keys(scoped, "a")
    assert [row.id for row in filtered.get()] == [3]
    assert len(scoped.get()) == 6


def test_invalid(scoped):
    with pytest.raises(ValueError):
        filters.requires(scoped, "unknown", ["a", "b"])

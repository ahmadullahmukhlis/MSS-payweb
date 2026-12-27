import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_sqlite_json_tree_search as filters


class FilterSqliteJsonTreeSearch(Model):
    __tablename__ = "test_orm_sqlite_json_tree_search"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[str | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterSqliteJsonTreeSearch.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [("{\"a\":{\"x\":1}}", 0), ("[{\"x\":\"ok\"}]", 0), ("{\"a\":[true,null]}", 0), ("{}", 0), ("bad", 0)]:
                FilterSqliteJsonTreeSearch.create(session, a=a, b=b, tenant=tenant)
        yield FilterSqliteJsonTreeSearch.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_descendant_key(scoped):
    filtered = filters.descendant_key(scoped, "a", "x")
    assert [row.id for row in filtered.get()] == [1, 2]
    assert len(scoped.get()) == 5


def test_string_fragment(scoped):
    filtered = filters.string_fragment(scoped, "a", "ok")
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 5


def test_numeric_leaf(scoped):
    filtered = filters.numeric_leaf(scoped, "a", 1, 2)
    assert [row.id for row in filtered.get()] == [1]
    assert len(scoped.get()) == 5


def test_path_type(scoped):
    filtered = filters.path_type(scoped, "a", "$.a", "array")
    assert [row.id for row in filtered.get()] == [3]
    assert len(scoped.get()) == 5


def test_leaf_budget_exceeded(scoped):
    filtered = filters.leaf_budget_exceeded(scoped, "a", 1)
    assert [row.id for row in filtered.get()] == [3]
    assert len(scoped.get()) == 5


def test_invalid(scoped):
    with pytest.raises(ValueError):
        filters.descendant_key(scoped, "unknown", "x")

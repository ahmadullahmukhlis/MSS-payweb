import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class Example(EloquentModel):
    __tablename__ = "eloquent_facade_text_filters_examples"
    __fillable__ = ("name", "score", "note")
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    score: Mapped[int]
    note: Mapped[str | None]


@pytest.fixture
def db():
    database = Database("sqlite:///:memory:")
    Model.metadata.create_all(database.engine, tables=[Example.__table__])
    try:
        yield database
    finally:
        database.dispose()


def seed():
    for name, score, note in [("a", 10, None), ("b", 20, "present"), ("c", 30, None)]:
        Example.create(name=name, score=score, note=note)


def test_where_like(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_like('name', 'a%', session=session).get()) == ["a"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_like('missing', 'a%', session=session)


def test_where_contains(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_contains('name', 'b', session=session).get()) == ["b"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_contains('missing', 'b', session=session)


def test_where_not_contains(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_not_contains('name', 'b', session=session).get()) == ["a","c"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_not_contains('missing', 'b', session=session)


def test_where_starts_with(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_starts_with('name', 'a', session=session).get()) == ["a"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_starts_with('missing', 'a', session=session)


def test_where_ends_with(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_ends_with('name', 'c', session=session).get()) == ["c"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_ends_with('missing', 'c', session=session)


def test_where_not_starts_with(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_not_starts_with('name', 'a', session=session).get()) == ["b","c"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_not_starts_with('missing', 'a', session=session)


def test_where_not_ends_with(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_not_ends_with('name', 'c', session=session).get()) == ["a","b"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_not_ends_with('missing', 'c', session=session)


def test_where_lower_equal(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_lower_equal('name', 'B', session=session).get()) == ["b"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_lower_equal('missing', 'B', session=session)


def test_where_trimmed_equal(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_trimmed_equal('name', 'a', session=session).get()) == ["a"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_trimmed_equal('missing', 'a', session=session)


def test_where_length_equal(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_length_equal('name', 1, session=session).get()) == ["a","b","c"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_length_equal('missing', 1, session=session)



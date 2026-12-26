import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class Example(EloquentModel):
    __tablename__ = "eloquent_facade_comparison_examples"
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


def test_where_greater_than(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_greater_than('score', 20, session=session).get()) == ["c"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_greater_than('missing', 20, session=session)


def test_where_greater_or_equal(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_greater_or_equal('score', 20, session=session).get()) == ["b","c"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_greater_or_equal('missing', 20, session=session)


def test_where_less_than(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_less_than('score', 20, session=session).get()) == ["a"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_less_than('missing', 20, session=session)


def test_where_less_or_equal(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_less_or_equal('score', 20, session=session).get()) == ["a","b"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_less_or_equal('missing', 20, session=session)


def test_where_not_equal(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_not_equal('score', 20, session=session).get()) == ["a","c"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_not_equal('missing', 20, session=session)


def test_where_half_open(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_half_open('score', 10, 30, session=session).get()) == ["a","b"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_half_open('missing', 10, 30, session=session)


def test_where_not_between(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_not_between('score', 10, 20, session=session).get()) == ["c"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_not_between('missing', 10, 20, session=session)


def test_where_distinct_from(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_distinct_from('note', 'present', session=session).get()) == ["a","c"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_distinct_from('missing', 'present', session=session)


def test_where_not_distinct_from(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_not_distinct_from('note', None, session=session).get()) == ["a","c"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_not_distinct_from('missing', None, session=session)


def test_where_modulo(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert sorted(row.name for row in Example.where_modulo('score', 20, session=session).get()) == ["b"]
        with pytest.raises(ValueError, match="Unknown mapped column"):
            Example.where_modulo('missing', 20, session=session)



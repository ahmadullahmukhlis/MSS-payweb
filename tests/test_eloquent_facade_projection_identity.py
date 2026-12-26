import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class Example(EloquentModel):
    __tablename__ = "eloquent_facade_projection_identity_examples"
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


def test_identity_entrypoints(db):
    with Eloquent.transaction(db):
        seed()
        assert Example.where_key(1).first().name == "a"
        assert Example.where_keys([1, 3]).count() == 2
        assert Example.where_key_not(1).count() == 2
        assert Example.where_keys_not([1, 3]).first().name == "b"


def test_projections(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert Example.pluck_map("name", "score", session=session) == {10: "a", 20: "b", 30: "c"}
        assert sorted(row["score"] for row in Example.pluck_rows(["score"])) == [10, 20, 30]
        assert sorted(Example.pluck_tuples(["score"])) == [(10,), (20,), (30,)]
        assert len(Example.distinct_rows(["note"])) == 2
        assert len(Example.first_n(2)) == 2
        assert len(Example.bounded_get(3)) == 3

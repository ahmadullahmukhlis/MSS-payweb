import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class EntryExample(EloquentModel):
    __tablename__ = "eloquent_model_query_entrypoint_examples"
    __fillable__ = ("name", "score", "note")
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    score: Mapped[int]
    note: Mapped[str | None]


@pytest.fixture
def db():
    database = Database("sqlite:///:memory:")
    Model.metadata.create_all(database.engine, tables=[EntryExample.__table__])
    yield database
    database.dispose()


def seed():
    EntryExample.create(name="a", score=10, note=None)
    EntryExample.create(name="b", score=20, note="present")
    EntryExample.create(name="c", score=30, note=None)


def test_model_filters(db):
    with Eloquent.transaction(db):
        seed()
        assert EntryExample.where_in("score", [10, 30]).count() == 2
        assert EntryExample.where_not_in("score", [10, 30]).first().name == "b"
        assert EntryExample.where_null("note").count() == 2
        assert EntryExample.where_not_null("note").first().name == "b"
        assert EntryExample.where_between("score", 10, 20).count() == 2
        assert EntryExample.where_in("score", []).count() == 0


def test_order_and_projection(db):
    with Eloquent.transaction(db):
        seed()
        assert EntryExample.order_by("score", descending=True).first().name == "c"
        assert EntryExample.latest("score").first().name == "c"
        assert EntryExample.oldest("score").first().name == "a"
        assert sorted(EntryExample.pluck("score")) == [10, 20, 30]


def test_sole_and_explicit_session(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert EntryExample.where("score", 20, session=session).sole().name == "b"
        with pytest.raises(Exception):
            EntryExample.sole(session=session)
        for method, args in [
            (EntryExample.where_in, ("missing", [1])),
            (EntryExample.where_not_in, ("missing", [1])),
            (EntryExample.where_null, ("missing",)),
            (EntryExample.where_not_null, ("missing",)),
            (EntryExample.where_between, ("missing", 1, 2)),
            (EntryExample.order_by, ("missing",)),
            (EntryExample.latest, ("missing",)),
            (EntryExample.oldest, ("missing",)),
            (EntryExample.pluck, ("missing",)),
        ]:
            with pytest.raises(ValueError, match="Unknown mapped column"):
                method(*args, session=session)


def test_single_model_sole(db):
    with Eloquent.transaction(db):
        item = EntryExample.create(name="only", score=1, note=None)
        assert EntryExample.sole() is item

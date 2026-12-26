import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class AggregateExample(EloquentModel):
    __tablename__ = "eloquent_aggregate_entrypoint_examples"
    __fillable__ = ("score", "note")
    id: Mapped[int] = mapped_column(primary_key=True)
    score: Mapped[int]
    note: Mapped[str | None]


@pytest.fixture
def db():
    database = Database("sqlite:///:memory:")
    Model.metadata.create_all(database.engine, tables=[AggregateExample.__table__])
    yield database
    database.dispose()


def test_aggregate_entrypoints(db):
    with Eloquent.transaction(db):
        assert AggregateExample.doesnt_exist()
        AggregateExample.create(score=10, note=None)
        AggregateExample.create(score=20, note="x")
        AggregateExample.create(score=30, note="x")
        assert not AggregateExample.doesnt_exist()
        assert AggregateExample.sum("score") == 60
        assert AggregateExample.avg("score") == 20
        assert AggregateExample.min("score") == 10
        assert AggregateExample.max("score") == 30
        assert AggregateExample.count_distinct("note") == 1
        assert AggregateExample.count_non_null("note") == 2
        assert AggregateExample.count_null("note") == 1
        assert set(AggregateExample.distinct_values("score")) == {10, 20, 30}
        assert AggregateExample.value("score") in {10, 20, 30}


def test_explicit_session_and_validation(db):
    with db.transaction() as session:
        AggregateExample.create(session, score=5, note=None)
        assert AggregateExample.sum("score", session=session) == 5
        for name in ("sum", "avg", "min", "max", "count_distinct",
                     "count_non_null", "count_null", "value", "distinct_values"):
            with pytest.raises(ValueError, match="Unknown mapped column"):
                getattr(AggregateExample, name)("missing", session=session)
    with pytest.raises(RuntimeError):
        AggregateExample.doesnt_exist()

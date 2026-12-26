from datetime import datetime, date, time
import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database, Model
from pyweb.eloquent import Eloquent, EloquentModel


class TemporalExample(EloquentModel):
    __tablename__ = "eloquent_temporal_predicate_examples"
    __fillable__ = ("stamp", "score")
    id: Mapped[int] = mapped_column(primary_key=True)
    stamp: Mapped[datetime]
    score: Mapped[int]


@pytest.fixture
def db():
    database = Database("sqlite:///:memory:")
    Model.metadata.create_all(database.engine, tables=[TemporalExample.__table__])
    yield database
    database.dispose()


def seed():
    TemporalExample.create(stamp=datetime(2025, 1, 2, 9, 30), score=10)
    TemporalExample.create(stamp=datetime(2026, 2, 3, 10, 45), score=20)
    TemporalExample.create(stamp=datetime(2026, 2, 4, 9, 30), score=30)


def test_temporal_predicates(db):
    with Eloquent.transaction(db):
        seed()
        assert TemporalExample.where_date("stamp", date(2026, 2, 3)).first().score == 20
        assert TemporalExample.where_year("stamp", 2026).count() == 2
        assert TemporalExample.where_month("stamp", 2).count() == 2
        assert TemporalExample.where_day("stamp", 4).first().score == 30
        assert TemporalExample.where_time("stamp", time(9, 30)).count() == 2
        with pytest.raises(ValueError):
            TemporalExample.where_month("stamp", 13)


def test_comparison_predicates(db):
    with Eloquent.transaction(db) as session:
        seed()
        assert TemporalExample.where_greater_than("score", 20).first().score == 30
        assert TemporalExample.where_greater_or_equal("score", 20).count() == 2
        assert TemporalExample.where_less_than("score", 20).first().score == 10
        assert TemporalExample.where_less_or_equal("score", 20).count() == 2
        assert TemporalExample.where_not_equal("score", 20, session=session).count() == 2
        with pytest.raises(ValueError, match="Unknown mapped column"):
            TemporalExample.where_greater_than("unknown", 10)

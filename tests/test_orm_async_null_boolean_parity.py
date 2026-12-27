import pytest
from sqlalchemy import Boolean, Integer, create_engine
from sqlalchemy.orm import Mapped, mapped_column, Session
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery

class AsyncNullBooleanRecord(Model):
    __tablename__ = "async_null_boolean_parity_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    active: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    score: Mapped[int | None] = mapped_column(Integer, nullable=True)

@pytest.mark.parametrize("method,args,expected", [
    ("where_not_null_all", (["active", "score"],), [1]),
    ("where_not_null_any", (["active", "score"],), [1, 2, 3]),
    ("where_true", ("active",), [1]),
    ("where_false", ("active",), [2]),
    ("where_distinct_from", ("score", 5), [2, 3, 4]),
])
def test_async_predicate_sql(method, args, expected):
    engine = create_engine("sqlite://")
    try:
        AsyncNullBooleanRecord.__table__.create(engine)
        with Session(engine) as session:
            session.add_all([
                AsyncNullBooleanRecord(id=1, active=True, score=5),
                AsyncNullBooleanRecord(id=2, active=False),
                AsyncNullBooleanRecord(id=3, score=9),
                AsyncNullBooleanRecord(id=4),
            ])
            session.flush()
            base = AsyncQuery(AsyncNullBooleanRecord, None)
            query = getattr(base, method)(*args).order("id")
            assert [r.id for r in session.scalars(query.statement)] == expected
            assert len(session.scalars(base.statement).all()) == 4
    finally:
        engine.dispose()

@pytest.mark.parametrize("method", ["where_not_null_all", "where_not_null_any"])
@pytest.mark.parametrize("names", [[], ["score", "score"], "score", [None]])
def test_invalid_selection(method, names):
    with pytest.raises(ValueError):
        getattr(AsyncQuery(AsyncNullBooleanRecord, None), method)(names)

import pytest
from sqlalchemy import Integer, create_engine
from sqlalchemy.orm import Mapped, mapped_column, Session
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery

class AsyncComparisonParityRecord(Model):
    __tablename__ = "async_comparison_parity_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)

@pytest.mark.parametrize("method,args,expected", [
    ("where_greater_than", (2,), [3]),
    ("where_greater_or_equal", (2,), [2, 3]),
    ("where_less_than", (2,), [1]),
    ("where_less_or_equal", (2,), [1, 2]),
    ("where_half_open", (1, 3), [1, 2]),
])
def test_comparison_statement(method, args, expected):
    engine = create_engine("sqlite://")
    try:
        AsyncComparisonParityRecord.__table__.create(engine)
        with Session(engine) as session:
            session.add_all(AsyncComparisonParityRecord(id=i) for i in (1, 2, 3))
            session.flush()
            base = AsyncQuery(AsyncComparisonParityRecord, None)
            query = getattr(base, method)("id", *args)
            assert [row.id for row in session.scalars(query.order("id").statement)] == expected
            assert len(session.scalars(base.statement).all()) == 3
            with pytest.raises(ValueError):
                getattr(base, method)("id", None, *args[1:])
    finally:
        engine.dispose()

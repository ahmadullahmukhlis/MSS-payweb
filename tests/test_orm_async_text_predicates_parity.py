import pytest
from sqlalchemy import Integer, String, create_engine
from sqlalchemy.orm import Mapped, mapped_column, Session
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery

class AsyncTextParityRecord(Model):
    __tablename__ = "async_text_parity_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    label: Mapped[str | None] = mapped_column(String, nullable=True)

@pytest.mark.parametrize("method,args,expected", [
    ("where_empty_string", (), [1]),
    ("where_not_empty_string", (), [2, 3, 4]),
    ("where_lower_equal", ("ALPHA",), [2, 3]),
    ("where_length_between", (4, 5), [2, 3]),
    ("where_trimmed_equal", ("alpha",), [3, 4]),
])
def test_text_predicate(method, args, expected):
    engine = create_engine("sqlite://")
    try:
        AsyncTextParityRecord.__table__.create(engine)
        with Session(engine) as session:
            session.add_all(AsyncTextParityRecord(id=i, label=v)
                            for i,v in enumerate(["", "Alpha", "alpha", " alpha ", None], 1))
            session.flush()
            base = AsyncQuery(AsyncTextParityRecord, None)
            query = getattr(base, method)("label", *args).order("id")
            assert [r.id for r in session.scalars(query.statement)] == expected
            assert len(session.scalars(base.statement).all()) == 5
    finally:
        engine.dispose()

@pytest.mark.parametrize("bounds", [(-1, 2), (3, 2), (True, 2)])
def test_invalid_length(bounds):
    with pytest.raises(ValueError):
        AsyncQuery(AsyncTextParityRecord, None).where_length_between("label", *bounds)

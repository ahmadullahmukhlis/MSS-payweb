import pytest
from sqlalchemy import Integer, String, create_engine
from sqlalchemy.orm import Mapped, mapped_column, Session
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery

class AsyncPatternParityRecord(Model):
    __tablename__ = "async_pattern_parity_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    label: Mapped[str | None] = mapped_column(String, nullable=True)

@pytest.mark.parametrize("method,args,kwargs,expected", [
    ("where_not_contains", ("%",), {}, [2, 3, 4]),
    ("where_not_starts_with", ("ab",), {}, [3, 4]),
    ("where_not_ends_with", ("b",), {}, [1, 3, 4]),
    ("where_like", ("AB%",), {"insensitive": True}, [1, 2]),
    ("where_length_equal", (2,), {}, [2]),
])
def test_patterns(method,args,kwargs,expected):
    engine = create_engine("sqlite://")
    try:
        AsyncPatternParityRecord.__table__.create(engine)
        with Session(engine) as session:
            session.add_all(AsyncPatternParityRecord(id=i,label=v)
                            for i,v in enumerate(["ab%", "ab", "xyz", "", None],1))
            session.flush()
            base=AsyncQuery(AsyncPatternParityRecord,None)
            query=getattr(base,method)("label",*args,**kwargs).order("id")
            assert [r.id for r in session.scalars(query.statement)] == expected
            assert len(session.scalars(base.statement).all()) == 5
    finally:
        engine.dispose()

@pytest.mark.parametrize("method,args", [
    ("where_not_contains", (None,)),
    ("where_not_starts_with", ("",)),
    ("where_not_ends_with", (3,)),
    ("where_like", (None,)),
    ("where_length_equal", (True,)),
])
def test_invalid_patterns(method,args):
    with pytest.raises(ValueError):
        getattr(AsyncQuery(AsyncPatternParityRecord,None),method)("label",*args)

import pytest
from sqlalchemy import create_engine, MetaData, Table, Column, Integer, select
from sqlalchemy.orm import Session
from pyweb.orm_query_column_pluck import pluck_require_one, pluck_optional_one

def test_scalar_cardinality():
    engine = create_engine("sqlite://")
    meta = MetaData()
    t = Table("items", meta, Column("id", Integer, primary_key=True), Column("value", Integer))
    meta.create_all(engine)
    try:
        with Session(engine) as session:
            session.execute(t.insert(), [{"id":1,"value":None},{"id":2,"value":7},{"id":3,"value":7}])
            stmt = select(t)
            assert pluck_optional_one(session, stmt.where(t.c.id == 9), t.c.value, default=42) == 42
            assert pluck_require_one(session, stmt.where(t.c.id == 1), t.c.value) is None
            assert pluck_require_one(session, stmt.where(t.c.id == 2), t.c.value) == 7
            with pytest.raises(LookupError):
                pluck_require_one(session, stmt, t.c.value)
            with pytest.raises(LookupError):
                pluck_optional_one(session, stmt.where(t.c.id > 1), t.c.value)
            with pytest.raises(LookupError):
                pluck_require_one(session, stmt.where(t.c.id == 9), t.c.value)
            assert pluck_require_one(session, stmt.order_by(t.c.id).limit(1), t.c.value) is None
    finally:
        engine.dispose()

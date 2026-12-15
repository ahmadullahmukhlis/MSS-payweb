import pytest
from sqlalchemy import String,create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model

class Value1269(Model):
    __tablename__="value_1269"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str|None]=mapped_column(String,nullable=True)

def test_value_or_fail_distinguishes_null_from_missing():
    engine=create_engine("sqlite://")
    Value1269.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([Value1269(id=1,name=None),Value1269(id=2,name="B")])
        session.flush()
        query=Value1269.query(session)
        assert query.order_by("id").value_or_fail("name") is None
        assert query.where_key(2).value_or_fail("name")=="B"
        with pytest.raises(Exception):query.where_key(3).value_or_fail("name")
    engine.dispose()

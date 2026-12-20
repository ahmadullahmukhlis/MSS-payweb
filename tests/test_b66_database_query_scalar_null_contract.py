
import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database
from pyweb.database_query_scalar_null_contract import scalar_or_missing
class B66NullableItem(Model):
    __tablename__="b66_nullable_scalar_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    value:Mapped[str|None]
@pytest.fixture
def query():
    db=Database("sqlite://")
    B66NullableItem.__table__.create(db.engine)
    with db.transaction() as s:
        B66NullableItem.create(s,id=1,value=None)
        B66NullableItem.create(s,id=2,value="x")
        yield B66NullableItem.query(s).order_by("id")
def test_limit_zero(query):
    assert scalar_or_missing(query.limit(0),"value")=={"found":False,"value":None}
def test_limit_one(query):
    assert scalar_or_missing(query.limit(1),"value")=={"found":True,"value":None}
def test_limit_two(query):
    with pytest.raises(ValueError): scalar_or_missing(query.limit(2),"value")
def test_offset(query):
    assert scalar_or_missing(query.offset(1).limit(1),"value")=={"found":True,"value":"x"}
def test_offset_past_end(query):
    assert scalar_or_missing(query.offset(2),"value")=={"found":False,"value":None}
@pytest.mark.parametrize("column", [None,True,[],"","missing"])
def test_invalid_column(query,column):
    with pytest.raises(ValueError): scalar_or_missing(query,column)

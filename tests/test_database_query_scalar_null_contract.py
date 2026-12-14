import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database
from pyweb.database_query_scalar_null_contract import scalar_or_missing
class NullableItem(Model):
    __tablename__="nullable_scalar_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    value:Mapped[str|None]
def test_scalar():
    db=Database("sqlite://")
    NullableItem.__table__.create(db.engine)
    with db.transaction() as s:
        NullableItem.create(s,id=1,value=None)
        q=NullableItem.query(s)
        assert scalar_or_missing(q.where("id",1),"value")=={"found":True,"value":None}
        assert scalar_or_missing(q.where("id",2),"value")=={"found":False,"value":None}
        NullableItem.create(s,id=2,value="x")
        with pytest.raises(ValueError):scalar_or_missing(q,"value")

import pytest
from sqlalchemy import Integer,String,create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model

class NumericAdjustment(Model):
    __tablename__="orm_sync_numeric_adjustment"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    balance:Mapped[int|None]=mapped_column(Integer,nullable=True)
    label:Mapped[str]=mapped_column(String)

def test_numeric_adjustment():
    engine=create_engine("sqlite://")
    try:
        NumericAdjustment.__table__.create(engine)
        with Session(engine) as s:
            s.add_all([NumericAdjustment(id=1,balance=5,label="a"),NumericAdjustment(id=2,balance=None,label="b")])
            s.flush()
            q=NumericAdjustment.query(s)
            assert q.increment("balance",3,allowed=("balance",))==1
            assert q.where_key(1).first().balance==8
            assert q.where_key(1).decrement("balance",2,allowed=("balance",))==1
            assert q.where_key(1).first().balance==6
            assert q.where_key(2).first().balance is None
            for name,amount,allowed in (("id",1,("id",)),("label",1,("label",)),("balance",True,("balance",)),("balance",float("inf"),("balance",)),("balance",1,())):
                with pytest.raises(ValueError):q.increment(name,amount,allowed=allowed)
            with pytest.raises(ValueError):q.limit(1).increment("balance",allowed=("balance",))
            s.rollback()
    finally:engine.dispose()

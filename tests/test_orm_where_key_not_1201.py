import pytest
from sqlalchemy import String,create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model

class KeyNot1201(Model):
    __tablename__="key_not_1201"
    tenant:Mapped[int]=mapped_column(primary_key=True)
    code:Mapped[str]=mapped_column(String,primary_key=True)

def test_composite_key_exclusion():
    engine=create_engine("sqlite://")
    KeyNot1201.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([KeyNot1201(tenant=1,code="a"),KeyNot1201(tenant=1,code="b"),KeyNot1201(tenant=2,code="a")])
        session.flush()
        query=KeyNot1201.query(session)
        assert {(row.tenant,row.code) for row in query.where_key_not((1,"a")).get()}=={(1,"b"),(2,"a")}
        assert query.count()==3
        with pytest.raises(ValueError):query.where_key_not((1,None))
    engine.dispose()

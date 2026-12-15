import pytest
from sqlalchemy import Integer, String, create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model

class WhereKey1177(Model):
    __tablename__="where_key_1177"
    tenant:Mapped[int]=mapped_column(Integer,primary_key=True)
    code:Mapped[str]=mapped_column(String,primary_key=True)

def test_composite_where_key():
    engine=create_engine("sqlite://")
    WhereKey1177.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([WhereKey1177(tenant=1,code="a"),WhereKey1177(tenant=2,code="a")])
        session.flush()
        query=WhereKey1177.query(session)
        assert query.where_key((2,"a")).first().tenant==2
        assert query.count()==2
        with pytest.raises(ValueError):query.where_key(1)
    engine.dispose()

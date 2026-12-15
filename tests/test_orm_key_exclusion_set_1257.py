import pytest
from sqlalchemy import String,create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model

class Exclude1257(Model):
    __tablename__="exclude_1257"
    tenant:Mapped[int]=mapped_column(primary_key=True)
    code:Mapped[str]=mapped_column(String,primary_key=True)

def test_exclusion_of_complete_keys():
    engine=create_engine("sqlite://")
    Exclude1257.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([Exclude1257(tenant=1,code="a"),Exclude1257(tenant=1,code="b"),Exclude1257(tenant=2,code="a")])
        session.flush()
        query=Exclude1257.query(session)
        assert [(r.tenant,r.code) for r in query.where_keys_not([(1,"a"),(2,"a")]).get()]==[(1,"b")]
        assert query.where_keys_not([]).count()==3
        with pytest.raises(ValueError):query.where_keys_not([(1,None)])
    engine.dispose()

import pytest
from sqlalchemy import String,create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model

class Keys1221(Model):
    __tablename__="keys_1221"
    tenant:Mapped[int]=mapped_column(primary_key=True)
    code:Mapped[str]=mapped_column(String,primary_key=True)

def test_where_keys_matches_whole_identities():
    engine=create_engine("sqlite://")
    Keys1221.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([Keys1221(tenant=1,code="a"),Keys1221(tenant=1,code="b"),Keys1221(tenant=2,code="b")])
        session.flush()
        query=Keys1221.query(session)
        assert {(r.tenant,r.code) for r in query.where_keys([(1,"a"),(2,"b")]).get()}=={(1,"a"),(2,"b")}
        assert query.where_keys([]).count()==0
        assert query.count()==3
        with pytest.raises(ValueError):query.where_keys([1])
    engine.dispose()

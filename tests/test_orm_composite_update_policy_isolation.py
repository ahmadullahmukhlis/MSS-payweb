from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from sqlalchemy import JSON
from pyweb import orm_composite_identity as identity

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="composite_auth_snapshot"
    tenant:Mapped[int]=mapped_column(primary_key=True)
    id:Mapped[int]=mapped_column(primary_key=True)
    data:Mapped[dict]=mapped_column(JSON)

def test_authorized_update_snapshot(monkeypatch):
    attrs={"tenant":1,"id":2}
    values={"data":{"count":1}}
    def authorize(actor,key,changes):
        key["tenant"]=99
        changes["data"]["count"]=99
        return True
    monkeypatch.setattr(identity,"identity_update_one",lambda s,m,k,v,**options:(k,v))
    assert identity.identity_authorized_update(None,Item,attrs,values,actor="owner",authorize=authorize,allowed=["data"])==(attrs,values)
    assert attrs=={"tenant":1,"id":2}
    assert values=={"data":{"count":1}}

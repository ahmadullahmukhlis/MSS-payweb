import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb import orm_optimistic_update as optimistic

class Base(DeclarativeBase):pass
class Record(Base):
    __tablename__="versioned_auth_preflight"
    id:Mapped[int]=mapped_column(primary_key=True)
    version:Mapped[int]
    title:Mapped[str]

def test_preflight_and_isolation(monkeypatch):
    calls=[]
    def authorize(actor,identity,values):
        calls.append(1)
        identity["id"]=99
        values["title"]="changed by policy"
        return True
    monkeypatch.setattr(optimistic,"optimistic_update_checked",lambda session,model,identity,version,values,**options:(identity,values))
    with pytest.raises(ValueError):
        optimistic.optimistic_authorized_update(None,Record,{"id":1},0,{"version":1},actor="owner",authorize=authorize)
    assert calls==[]
    assert optimistic.optimistic_authorized_update(None,Record,{"id":1},0,{"title":"new"},actor="owner",authorize=authorize)==({"id":1},{"title":"new"})

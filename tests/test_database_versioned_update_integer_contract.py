import pytest
from sqlalchemy import JSON
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb import database_orm_optimistic_version_update as versioned

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="version_policy_snapshot"
    id:Mapped[int]=mapped_column(primary_key=True)
    version:Mapped[int]
    data:Mapped[dict]=mapped_column(JSON)
class Invalid(Base):
    __tablename__="invalid_version_type"
    id:Mapped[int]=mapped_column(primary_key=True)
    version:Mapped[str]
    name:Mapped[str]

def test_contract_and_isolation(monkeypatch):
    with pytest.raises(ValueError):versioned.version_contract(Invalid,["name"])
    with pytest.raises(ValueError):versioned.versioned_update(None,Item,1,2**63-1,{"data":{}},allowed=["data"])
    rows=[{"identity":1,"expected":1,"values":{"data":{"x":1}}}]
    def authorize(actor,key,values):
        values["data"]["x"]=99
        rows[0]["values"]["data"]["x"]=88
        return True
    monkeypatch.setattr(versioned,"version_batch_apply",lambda s,m,rows,**kw:rows)
    result=versioned.version_batch_authorized(None,Item,rows,actor="owner",authorize=authorize,allowed=["data"])
    assert result[0]["values"]=={"data":{"x":1}}

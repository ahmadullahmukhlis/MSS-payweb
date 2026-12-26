import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from sqlalchemy import JSON
from pyweb import orm_optimistic_versioning as versioning

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="versioned_snapshot"
    id:Mapped[int]=mapped_column(primary_key=True)
    version:Mapped[int]
    attrs:Mapped[dict]=mapped_column(JSON)

def test_frozen_batch(monkeypatch):
    contract=versioning.versioned_update_contract(Item,["attrs"])
    rows=[{"identity":1,"version":0,"changes":{"attrs":{"n":1}}}]
    def authorize(actor,key,changes):
        changes["attrs"]["n"]=99
        rows[0]["changes"]["attrs"]["n"]=88
        return True
    monkeypatch.setattr(versioning,"versioned_batch_apply",lambda s,m,r,c:r)
    result=versioning.versioned_batch_authorized(None,Item,rows,contract,actor="owner",authorize=authorize)
    assert result[0]["changes"]=={"attrs":{"n":1}}
    with pytest.raises(ValueError):versioning.versioned_batch_inventory([{**rows[0],"version":-1}],contract)

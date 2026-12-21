import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.database_orm_optimistic_version_update import *
class Item(Model):
    __tablename__="optimistic_dec21z_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    version:Mapped[int]=mapped_column(default=0)
    name:Mapped[str]
@pytest.fixture
def db():
    d=Database("sqlite://");Item.__table__.create(d.engine)
    with d.transaction() as s:s.add_all([Item(id=1,name="a",version=0),Item(id=2,name="b",version=0)])
    try:yield d
    finally:d.dispose()
def entry(i=1,v=0):return {"identity":i,"expected":v,"values":{"name":"new"}}
def test_contract():
    with pytest.raises(ValueError):version_contract(Item,["id"])
def test_entry():
    with pytest.raises(ValueError):version_update_entry(Item,1,True,{"name":"x"},allowed=["name"])
def test_required(db):
    with db.transaction() as s:assert version_update_required(s,Item,**entry(),allowed=["name"])==1
def test_read(db):
    with db.transaction() as s:assert version_read(s,Item,1)==0
def test_plan():
    with pytest.raises(ValueError):version_batch_plan(Item,[entry(),entry()],allowed=["name"])
def test_batch(db):
    with db.transaction() as s:
        with pytest.raises(VersionConflict):version_batch_apply(s,Item,[entry(),entry(2,1)],allowed=["name"])
        assert version_read(s,Item,1)==0
def test_authorize(db):
    with db.transaction() as s:
        with pytest.raises(PermissionError):version_batch_authorized(s,Item,[entry()],actor=1,authorize=lambda *_:False,allowed=["name"])
def test_transaction(db):assert version_batch_transaction(db,Item,[entry()],allowed=["name"])==((1,1),)
def test_status(db):
    with db.transaction() as s:assert version_update_status(s,Item,1,0)["matches"]
def test_etag():assert version_update_etag(2)=='"v2"'

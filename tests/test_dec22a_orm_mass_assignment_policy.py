import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.orm_mass_assignment_policy import *
class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="assign_dec22a"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
C=assignment_validation_contract(Item,AssignmentPolicy(["name"]),{"name":lambda v:isinstance(v,str) and bool(v)},required=["name"])
def allow(*_):return True
@pytest.fixture
def db():
    e=create_engine("sqlite://");Base.metadata.create_all(e)
    with Session(e) as s,s.begin():yield s
    e.dispose()
def test_model():
    with pytest.raises(ValueError):assignment_model_policy(Item,AssignmentPolicy(["id"]))
def test_contract():
    with pytest.raises(ValueError):assignment_validation_contract(Item,AssignmentPolicy(["name"]),{"id":str})
def test_values():
    with pytest.raises(ValueError):assignment_validate_values({"name":""},C)
def test_authorize():
    with pytest.raises(PermissionError):assignment_authorize_values({"name":"a"},actor=None,authorize=allow)
def test_create(db):
    r=assignment_create_model(db,Item,{"name":"a"},C,actor=1,authorize=allow);db.flush();assert r.id==1
def test_update(db):
    r=Item(name="a");db.add(r);db.flush();assert assignment_update_model(db,r,{"name":"b"},C,actor=1,authorize=allow).name=="b"
def test_batch(db):assert len(assignment_create_batch(db,Item,[{"name":"a"},{"name":"b"}],C,actor=1,authorize=allow))==2
def test_report():assert assignment_contract_report(C)["required"]==("name",)
def test_preview():assert assignment_patch_preview(Item(name="a"),{"name":"b"},C)=={"name":{"before":"a","after":"b"}}
def test_service(db):assert assignment_service(Item,C,allow)(db,1,{"name":"a"}).name=="a"

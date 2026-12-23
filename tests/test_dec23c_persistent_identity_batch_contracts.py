from pyweb.orm_model_persistent_identity import *
from sqlalchemy import create_engine,Integer,String
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
import pytest
class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__="items"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    name:Mapped[str]=mapped_column(String)
    note:Mapped[str|None]=mapped_column(String,nullable=True)
@pytest.fixture
def sample():
    e=create_engine("sqlite://");Base.metadata.create_all(e)
    with Session(e) as s:
        row=Item(id=1,name="old",note="x");s.add(row);s.flush()
        yield s,row
    e.dispose()

def test_identity_columns(sample):
    assert identity_columns(sample[1])==("id",)

def test_identity_mapping(sample):
    assert identity_mapping(sample[1])=={"id":1}

def test_identity_model(sample):
    assert identity_model(sample[1]) is Item

def test_identity_require_session(sample):
    assert identity_require_session(sample[1],sample[0]) is sample[1]

def test_identity_reload(sample):
    assert identity_reload(sample[1],sample[0]) is sample[1]

def test_identity_inventory(sample):
    assert identity_inventory([sample[1]])==((Item,(1,),None),)

def test_identity_require_distinct(sample):
    assert len(identity_require_distinct([sample[1]]))==1

def test_identity_group_models(sample):
    assert identity_group_models([sample[1]])=={Item:(((1,),None),)}

def test_identity_matches_mapping(sample):
    assert identity_matches_mapping(sample[1],{"id":1})

def test_identity_session_report(sample):
    assert identity_session_report([sample[1]],sample[0])["attached"]==1

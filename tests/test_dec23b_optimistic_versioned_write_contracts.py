from pyweb.orm_optimistic_update import *
import pytest
from sqlalchemy import create_engine,Integer,String,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__="items"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    version:Mapped[int]=mapped_column(Integer)
    name:Mapped[str]=mapped_column(String)
@pytest.fixture
def session():
    e=create_engine("sqlite://");Base.metadata.create_all(e)
    with Session(e) as s, s.begin():
        s.add(Item(id=1,version=0,name="a"));s.flush();yield s
    e.dispose()

def test_versioned_fields(session):
    assert versioned_fields(Item)=={"identity":("id",),"version":"version","writable":("name",)}

def test_validate_versioned_write(session):
    assert validate_versioned_write(Item,{"id":1},0,{"name":"b"})=={"name":"b"}

def test_optimistic_update_checked(session):
    assert optimistic_update_checked(session,Item,{"id":1},0,{"name":"b"})==1

def test_optimistic_try_update(session):
    assert optimistic_try_update(session,Item,{"id":1},9,{"name":"b"})=={"updated":False,"version":None}

def test_optimistic_version(session):
    assert optimistic_version(session,Item,{"id":1})==0

def test_optimistic_matches(session):
    assert optimistic_matches(session,Item,{"id":1},0)

def test_optimistic_require_version(session):
    assert optimistic_require_version(session,Item,{"id":1},0)==0

def test_optimistic_batch(session):
    assert optimistic_batch(session,Item,[({"id":1},0,{"name":"b"}),({"id":1},1,{"name":"c"})])==(1,2)

def test_optimistic_authorized_update(session):
    assert optimistic_authorized_update(session,Item,{"id":1},0,{"name":"b"},actor="u",authorize=lambda *a:True)==1

def test_optimistic_touch(session):
    assert optimistic_touch(session,Item,{"id":1},0)==1

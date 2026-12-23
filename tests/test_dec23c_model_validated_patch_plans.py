from pyweb.orm_explicit_column_updates import *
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

def test_patchable_columns(sample):
    assert set(patchable_columns(sample[1]))=={"name","note"}

def test_patch_contract(sample):
    assert patch_contract(sample[1],["note"],nullable=["note"])["nullable"]=={"note"}

def test_prepare_patch(sample):
    assert prepare_patch(sample[1],{"note":None},allowed=["note"],nullable=["note"])=={"note":None}

def test_patch_changes(sample):
    assert patch_changes(sample[1],{"name":"new"},allowed=["name"])["name"]=={"before":"old","after":"new"}

def test_patch_if_changed(sample):
    assert patch_if_changed(sample[1],{"name":"old"},allowed=["name"])==()

def test_patch_require_original(sample):
    assert patch_require_original(sample[1],{"name":"old"}) is sample[1]

def test_patch_conditional(sample):
    assert patch_conditional(sample[1],{"name":"new"},{"name":"old"},allowed=["name"])==("name",)

def test_patch_authorized(sample):
    assert patch_authorized(sample[1],{"name":"new"},actor="u",authorize=lambda *a:True,allowed=["name"]).name=="new"

def test_patch_transform(sample):
    assert patch_transform(sample[1],{"name":"new"},{"name":str.upper},allowed=["name"])=={"name":"NEW"}

def test_patch_validate_batch(sample):
    assert patch_validate_batch([(sample[1],{"name":"new"})],allowed=["name"])[0][1]=={"name":"new"}

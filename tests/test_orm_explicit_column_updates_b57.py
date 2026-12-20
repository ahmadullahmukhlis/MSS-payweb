import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_explicit_column_updates import apply_patch as patch
class Base(DeclarativeBase):pass
class Row(Base):
    __tablename__='b57_patch'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    note:Mapped[str|None]
def row():return Row(id=1,name='old',note='x')

def test_contract_1():
    r=row();assert patch(r,{'name':'new'},allowed=['name']) is r and r.name=='new'

def test_contract_2():
    r=row();patch(r,{'note':None},allowed=['note'],nullable=['note']);assert r.note is None

def test_contract_3():
    r=row()
    with pytest.raises(ValueError):patch(r,{'name':'new','note':None},allowed=['name','note'])
    assert r.name=='old'

def test_contract_4():
    with pytest.raises(ValueError):patch(row(),{'id':2},allowed=['id'])

def test_contract_5():
    with pytest.raises(ValueError):patch(row(),{'name':'new'},allowed=['name'],immutable=['name'])

def test_contract_6():
    with pytest.raises(ValueError):patch(row(),{},allowed=['missing'])

def test_contract_7():
    with pytest.raises(ValueError):patch(row(),{},allowed=['name'],nullable=['note'])

def test_contract_8():
    with pytest.raises(ValueError):patch(row(),{},allowed='name')

def test_contract_9():
    with pytest.raises(ValueError):patch(row(),{'name':None},allowed=['name'],nullable=['name'])

def test_contract_10():
    r=row();assert patch(r,{},allowed=[]) is r

from pyweb import model_tools as m
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String,Integer
import pytest
class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__='item'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(String)
    count:Mapped[int]=mapped_column(Integer)
    __fillable__=('name','count')
    __casts__={'count':int}
def item(): return Item(name='a',count=1)

def test_has_fillable_fields():
    assert m.has_fillable_fields(Item,'name','count')

def test_missing_fillable_fields():
    assert m.missing_fillable_fields(Item,{'name':'a'})==('count',)

def test_fillable_only():
    assert m.fillable_only(item(),'count')=={'count':1}

def test_fillable_except():
    assert m.fillable_except(item(),'count')=={'name':'a'}

def test_fillable_cast_names():
    assert m.fillable_cast_names(Item)==('count',)

def test_fillable_changed_fields():
    assert m.fillable_changed_fields(item(),{'count':'2'})==('count',)

def test_fillable_has_changes():
    assert not m.fillable_has_changes(item(),{'count':'1'})

def test_fillable_patch():
    assert m.fillable_patch(item(),{'count':'2','name':'a'})=={'count':2}

def test_fill_changed():
    assert m.fill_changed(item(),{'count':'3'}).count==3

def test_require_fillable_fields():
    assert m.require_fillable_fields(Item,{'name':'a','count':'3'})=={'name':'a','count':3}

def test_rejects_unfillable():
    with pytest.raises(ValueError): m.fill_changed(item(),{'id':3})

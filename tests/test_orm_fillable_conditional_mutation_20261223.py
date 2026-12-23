import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model
from pyweb import model_tools as m
class Example(Model):
    __tablename__="fillable_example_20261223c"
    __fillable__=("name","quantity")
    __casts__={"quantity":int}
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    quantity:Mapped[int]
@pytest.fixture
def obj(): return Example(name="old",quantity=2)

def test_fillable_column_metadata(obj):
    assert m.fillable_column_metadata(obj)['quantity']=={'nullable':False,'cast':True}

def test_fillable_required(obj):
    assert m.fillable_required(obj)==('name','quantity')

def test_fillable_null_fields(obj):
    assert m.fillable_null_fields(obj)==()

def test_fillable_select_casts(obj):
    assert m.fillable_select_casts(obj,['quantity'])=={'quantity':int}

def test_fillable_validate_required(obj):
    assert m.fillable_validate_required(obj,{'name':'x','quantity':'3'})=={'name':'x','quantity':3}

def test_fillable_compare(obj):
    assert m.fillable_compare(obj,{'quantity':'2'})

def test_fill_compare_and_set(obj):
    assert m.fill_compare_and_set(obj,{'quantity':2},{'quantity':'3'}) and obj.quantity==3

def test_fill_transform(obj):
    assert m.fill_transform(obj,{'quantity':lambda v:v+1}).quantity==3

def test_fill_with_defaults(obj):
    assert m.fill_with_defaults(obj,{'name':'new'},{'quantity':3}).quantity==3

def test_fillable_assignment_report(obj):
    assert m.fillable_assignment_report(obj,{'quantity':'2','name':'new'})['changed']==('name',)

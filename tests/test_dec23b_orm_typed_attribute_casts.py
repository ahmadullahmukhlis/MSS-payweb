from pyweb.orm_attribute_cast_registry import *
from decimal import Decimal
def registry(): return CastRegistry({"n":int,"name":str.upper})

def test_cast_value():
    assert registry().cast_value("n","2")==2

def test_cast_required():
    assert registry().cast_required({"n":"2"},["n"])=={"n":2}

def test_cast_strict():
    assert registry().cast_strict({"n":"2"})=={"n":2}

def test_with_cast():
    assert registry().with_cast("x",float).cast_value("x","1.5")==1.5

def test_without_cast():
    assert registry().without_cast("n").fields()==("name",)

def test_select_casts():
    assert registry().select_casts(["n"]).fields()==("n",)

def test_compose_cast():
    assert registry().compose_cast("n",lambda x:x+1).cast_value("n","2")==3

def test_merge():
    assert registry().merge(CastRegistry({"x":float})).fields()==("n","name","x")

def test_cast_batch():
    assert registry().cast_batch([{"n":"2"}])==({"n":2},)

def test_cast_type_contract():
    assert registry().cast_type_contract({"n":"2"},{"n":int})=={"n":2}

from pyweb.optional_value import OptionalValue
import pytest

def test_present():
    assert OptionalValue(0).present()
def test_empty():
    assert OptionalValue().empty()
def test_get():
    assert OptionalValue().get(4)==4
def test_require():
    with pytest.raises(LookupError): OptionalValue().require()
def test_map():
    assert OptionalValue(2).map(lambda x:x*3).get()==6
def test_flat_map():
    assert OptionalValue(2).flat_map(lambda x:OptionalValue(x+1)).get()==3
def test_filter():
    assert OptionalValue(2).filter(lambda x:x>3).empty()
def test_or_else():
    assert OptionalValue().or_else(lambda:7)==7
def test_item():
    assert OptionalValue({'x':[1]}).item('x').item(0).get()==1
def test_tap():
    values=[]
    obj=OptionalValue(4)
    assert obj.tap(values.append) is obj and values==[4]

from pyweb.fluent import Fluent
import pytest

def test_all():
    f=Fluent({'x':[1]})
    copy=f.all()
    copy['x'].append(2)
    assert f.all()=={'x':[1]}
def test_get():
    assert Fluent().get('x',3)==3
def test_has():
    assert Fluent({'x':None}).has('x')
def test_require():
    with pytest.raises(KeyError): Fluent().require('x')
def test_with_value():
    f=Fluent()
    assert f.with_value('x',2).get('x')==2 and not f.has('x')
def test_merge():
    assert Fluent({'x':1}).merge({'x':2,'y':3}).all()=={'x':2,'y':3}
def test_without():
    assert Fluent({'x':1,'y':2}).without('x').all()=={'y':2}
def test_only():
    assert Fluent({'x':1,'y':2}).only('x').all()=={'x':1}
def test_defaults():
    assert Fluent({'x':None}).defaults({'x':3,'y':2}).all()=={'x':None,'y':2}
def test_when():
    assert Fluent().when(True,lambda f:f.with_value('x',1)).get('x')==1

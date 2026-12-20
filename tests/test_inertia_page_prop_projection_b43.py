import pytest
from pyweb.inertia_page_prop_projection import project_props

def test_required():
    assert project_props({'a':1},['a'])=={'a':1}

def test_missing():
    with pytest.raises(KeyError): project_props({},['a'])

def test_optional_missing():
    assert project_props({},[],optional=['a'])=={}

def test_optional_null():
    assert project_props({'a':None},[],optional=['a'])=={'a':None}

def test_exclude_other():
    assert project_props({'a':1,'secret':2},['a'])=={'a':1}

def test_order():
    assert list(project_props({'a':1,'b':2},['b'],optional=['a']))==['b','a']

def test_reserved():
    with pytest.raises(ValueError): project_props({},[],optional=['__proto__'])

def test_overlap():
    with pytest.raises(ValueError): project_props({'a':1},['a'],optional=['a'])

def test_scalar():
    with pytest.raises(ValueError): project_props({},'a')

def test_budget():
    with pytest.raises(ValueError): project_props({'a':1},['a'],optional=['b'],maximum=1)

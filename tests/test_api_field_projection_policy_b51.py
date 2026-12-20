import pytest
from itertools import repeat
from pyweb.api_field_projection_policy import project
R={'id':1,'name':'A','private':'secret'}
def run(fields,**kw):return project(R,fields,allowed=['id','name','missing'],**kw)

def test_selected():
    assert run(['name'])=={'name':'A'}

def test_required():
    assert list(run(['name'],required=['id']))==['id','name']

def test_dedupe():
    assert run(['id','id'],required=['id'])=={'id':1}

def test_private_denied():
    with pytest.raises(ValueError):run(['private'])

def test_missing_legacy():
    assert run(['missing'])=={}

def test_strict_missing():
    with pytest.raises(ValueError):run(['missing'],strict=True)

def test_strict_present():
    assert run(['id'],strict=True)=={'id':1}

def test_scalar():
    with pytest.raises(ValueError):run('id')

def test_infinite():
    with pytest.raises(ValueError):run(repeat('id'))

def test_invalid_flag():
    with pytest.raises(ValueError):run(['id'],strict=1)

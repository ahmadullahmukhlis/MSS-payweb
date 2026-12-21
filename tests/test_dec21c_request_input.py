from pyweb.request_input import RequestInput
import pytest
def data(): return RequestInput({'name':'A','count':'3','active':'yes','tags':['x'],'empty':None})
def test_all():
    r=data();r.all()['tags'].append('y')
    assert r.array('tags')==['x']
def test_input(): assert data().input('missing',7)==7
def test_has(): assert data().has('empty')
def test_filled(): assert not data().filled('empty') and RequestInput({'x':0}).filled('x')
def test_only(): assert data().only('name','missing')=={'name':'A'}
def test_except_keys(): assert 'active' not in data().except_keys('active')
def test_string(): assert data().string('name')=='A'
def test_integer(): assert data().integer('count')==3
def test_boolean():
    assert data().boolean('active')
    with pytest.raises(ValueError): RequestInput({'x':2}).boolean('x')
def test_array(): assert data().array('tags')==['x']

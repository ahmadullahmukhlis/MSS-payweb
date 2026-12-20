import pytest
from pyweb.monitoring_counter_delta import counter_delta

def test_increment():
    assert counter_delta({'a':1},{'a':4})['delta']=={'a':3}

def test_unchanged():
    assert counter_delta({'a':1},{'a':1})['total']==0

def test_multiple():
    assert counter_delta({'a':1,'b':2},{'a':3,'b':4})['total']==4

def test_reset_rejected():
    with pytest.raises(ValueError): counter_delta({'a':4},{'a':1})

def test_reset_current():
    assert counter_delta({'a':4},{'a':1},reset='current')=={'delta':{'a':1},'resets':('a',),'total':1}

def test_label_mismatch():
    with pytest.raises(ValueError): counter_delta({'a':1},{'b':1})

def test_negative():
    with pytest.raises(ValueError): counter_delta({'a':-1},{'a':1})

def test_boolean():
    with pytest.raises(ValueError): counter_delta({'a':False},{'a':1})

def test_limit():
    with pytest.raises(ValueError): counter_delta({'a':1,'b':1},{'a':1,'b':1},maximum=1)

def test_empty():
    assert counter_delta({}, {})['total']==0

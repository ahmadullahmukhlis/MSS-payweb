import pytest
from pyweb.nested_atomic_patch_contract import apply_patch
def run(ops, **kwargs):
    return apply_patch({'a':{'b':1,'c':2}},ops,allowed=['a.b','a.c','a.d'],**kwargs)

def test_set_nested():
    assert run([{'op':'set','path':'a.b','value':3}])['a']['b']==3

def test_new_leaf():
    assert run([{'op':'set','path':'a.d','value':None}])['a']['d'] is None

def test_remove():
    assert 'c' not in run([{'op':'remove','path':'a.c'}])['a']

def test_ordered_test():
    assert run([{'op':'set','path':'a.b','value':3},{'op':'test','path':'a.b','value':3}])['a']['b']==3

def test_test_mismatch():
    with pytest.raises(ValueError): run([{'op':'test','path':'a.b','value':3}])

def test_missing_remove():
    with pytest.raises(ValueError): run([{'op':'remove','path':'a.d'}])

def test_path_allowlist():
    with pytest.raises(ValueError): run([{'op':'set','path':'a','value':0}])

def test_extra_field():
    with pytest.raises(ValueError): run([{'op':'remove','path':'a.c','value':2}])

def test_operation_budget():
    with pytest.raises(ValueError): run([{'op':'remove','path':'a.c'}]*2,maximum=1)

def test_atomic_failure():
    data={'a':1}
    with pytest.raises(ValueError): apply_patch(data,[{'op':'set','path':'a','value':2},{'op':'test','path':'a','value':3}],allowed=['a'])
    assert data=={'a':1}

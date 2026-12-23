import pytest
from pyweb import api_json_patch as m

def test_patch_budget():
    with pytest.raises(ValueError):m.patch_budget({'a':1},2)

def test_patch_operation():
    with pytest.raises(ValueError):m.patch_operation({'op':'move','path':'/a'})

def test_patch_document():
    assert m.patch_document([{'op':'remove','path':'/x'}])[0]['op']=='remove'

def test_patch_accesses():
    assert m.patch_accesses({'op':'move','from':'/a','path':'/b'})=={'reads':('/a',),'writes':('/b','/a')}

def test_patch_require_access():
    with pytest.raises(PermissionError):m.patch_require_access([{'op':'copy','from':'/secret','path':'/public'}],readable=[],writable=['/public'])

def test_json_equal():
    assert not m.json_equal({'x':True},{'x':1})

def test_patch_apply_one():
    assert m.patch_apply_one({'a':[1,2]},{'op':'move','from':'/a/0','path':'/a/1'})=={'a':[2,1]}

def test_apply_json_patch():
    data={'x':1};assert m.apply_json_patch(data,[{'op':'replace','path':'/x','value':2}],readable=[],writable=['/x'])=={'x':2} and data=={'x':1}

def test_authorized_json_patch():
    with pytest.raises(PermissionError):m.authorized_json_patch({'a':1},[{'op':'remove','path':'/a'}],actor='u',authorize=lambda *a:False,readable=[],writable=['/a'])

def test_patch_response():
    assert m.patch_response({'x':1},[],readable=[],writable=[]).status_code==200

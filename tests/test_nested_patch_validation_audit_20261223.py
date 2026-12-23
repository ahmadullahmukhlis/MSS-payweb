import pytest
from pyweb import nested_atomic_patch_contract as p

def test_patch_set():
    assert p.patch_set('a',1)=={'op':'set','path':'a','value':1}

def test_patch_remove():
    assert p.patch_remove('a')=={'op':'remove','path':'a'}

def test_patch_test():
    assert p.patch_test('a',1)['op']=='test'

def test_patch_paths():
    assert p.patch_paths([p.patch_set('a',1),p.patch_test('a',1)])==('a',)

def test_patch_preview():
    assert p.patch_preview({'a':1},[p.patch_set('a',2)],allowed=['a'])['changes']['a']['after']==2

def test_patch_changed_paths():
    assert p.patch_changed_paths({'a':1},[p.patch_set('a',1)],allowed=['a'])==()

def test_patch_digest():
    assert len(p.patch_digest([p.patch_set('a',1)]))==64

def test_patch_confirmed():
    ops=[p.patch_set('a',2)]
    assert p.patch_confirmed({'a':1},ops,allowed=['a'],expected=p.patch_digest(ops))=={'a':2}

def test_patch_authorized():
    with pytest.raises(PermissionError): p.patch_authorized({'a':1},[p.patch_set('a',2)],allowed=['a'],actor='user',authorize=lambda *a:False)

def test_patch_compose():
    assert len(p.patch_compose([p.patch_set('a',1)],[p.patch_remove('a')]))==2

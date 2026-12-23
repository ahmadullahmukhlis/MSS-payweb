import pytest
from pyweb import filesystem_object_key_policy as m

def test_object_key_inventory():
    assert m.object_key_inventory(['a/b','a/c'])==('a/b','a/c')

def test_object_prefix_groups():
    assert m.object_prefix_groups(['a/b','b/c'])=={'a':('a/b',),'b':('b/c',)}

def test_object_select_prefix():
    assert m.object_select_prefix(['a/b','ab/c'],'a')==('a/b',)

def test_object_inventory_diff():
    assert m.object_inventory_diff(['a'],['b'])['removed']==('a',)

def test_object_move_plan():
    assert m.object_move_plan(['a/b'],'a','c')=={'a/b':'c/b'}

def test_object_move_conflicts():
    assert m.object_move_conflicts({'a/b':'c/b'},['c/b'])==('c/b',)

def test_object_authorized_batch():
    with pytest.raises(PermissionError):m.object_authorized_batch('a',['b','c'],actor='u',authorize=lambda *x:x[-1]=='a/b',action='read')

def test_object_batch_execute():
    assert m.object_batch_execute('a',['b'],str.upper,actor='u',authorize=lambda *x:True,action='read')=={'a/b':'A/B'}

def test_object_move_authorized():
    assert m.object_move_authorized(['a/b'],'a','c',actor='u',authorize=lambda *x:True)=={'a/b':'c/b'}

def test_object_plan_digest():
    assert len(m.object_plan_digest({'a':'b'}))==64

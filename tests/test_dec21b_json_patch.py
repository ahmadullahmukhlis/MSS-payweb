from pyweb.json_serialization import pointer_join, pointer_parent, pointer_depth, pointer_add, pointer_replace, pointer_remove, pointer_copy, pointer_move, pointer_test, apply_json_patch
import pytest

def test_pointer_join():
    assert pointer_join('a/b','~') == '/a~1b/~0'

def test_pointer_parent():
    assert pointer_parent('/a/b') == '/a'

def test_pointer_depth():
    assert pointer_depth('/a/b') == 2

def test_pointer_add():
    assert pointer_add({'a':[1,3]},'/a/1',2) == {'a':[1,2,3]}

def test_pointer_replace():
    assert pointer_replace({'a':1},'/a',2) == {'a':2}

def test_pointer_remove():
    assert pointer_remove({'a':[1,2]},'/a/0') == {'a':[2]}

def test_pointer_copy():
    assert pointer_copy({'a':{'x':1}},'/a','/b') == {'a':{'x':1},'b':{'x':1}}

def test_pointer_move():
    assert pointer_move({'a':[1,2]},'/a/0','/a/-') == {'a':[2,1]}

def test_pointer_test():
    assert pointer_test({'a':True},'/a',1) == False

def test_apply_json_patch():
    assert apply_json_patch({'a':1},[{'op':'replace','path':'/a','value':2}]) == {'a':2}

def test_patch_atomic_failure():
    original={'a':1}
    with pytest.raises(ValueError):
        apply_json_patch(original,[{'op':'replace','path':'/a','value':2},{'op':'test','path':'/a','value':3}])
    assert original=={'a':1}

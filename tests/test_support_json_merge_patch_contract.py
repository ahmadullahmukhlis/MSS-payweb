from pyweb.support_json_merge_patch_contract import *

def test_merge_patch():
    assert merge_patch({'a':1,'b':2},{'a':None,'c':3}) == {'b':2,'c':3}


def test_patch_paths():
    assert patch_paths({'a':{'b':2}}) == [('a','b')]


def test_patch_removals():
    assert patch_removals({'a':{'b':None}}) == [('a','b')]


def test_patch_is_noop():
    assert patch_is_noop({'a':1},{'a':1}) == True


def test_patch_require_object():
    assert patch_require_object({'a':1}) == {'a':1}


def test_patch_depth():
    assert patch_depth({'a':{'b':2}}) == 2


def test_patch_limit():
    assert patch_limit({'a':1},1,1) == {'a':1}


def test_patch_apply_many():
    assert patch_apply_many({},[{'a':1},{'b':2}]) == {'a':1,'b':2}


def test_patch_require_roots():
    assert patch_require_roots({'a':1},['a']) == {'a':1}


def test_patch_require_no_removals():
    assert patch_require_no_removals({'a':2}) == {'a':2}

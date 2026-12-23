import pytest
from pyweb import filesystem_paths as p

def test_path_top_level():
    assert p.path_top_level('a/b.txt')=='a'

def test_path_is_sibling():
    assert p.path_is_sibling('a/b','a/c')

def test_path_without_extension():
    assert p.path_without_extension('a/b.txt')=='a/b'

def test_path_by_top_level():
    assert p.path_by_top_level(['a/b','a/c','d/e'])=={'a':('a/b','a/c'),'d':('d/e',)}

def test_path_at_depth():
    assert p.path_at_depth(['a','b/c'],2)==('b/c',)

def test_path_select_names():
    assert p.path_select_names(['a/x','b/y'],['x'])==('a/x',)

def test_path_inventory_diff():
    assert p.path_inventory_diff(['a','b'],['b','c'])=={'added':('c',),'removed':('a',),'retained':('b',)}

def test_path_copy_plan():
    assert p.path_copy_plan(['a/b'],'a','c')=={'a/b':'c/b'}

def test_path_missing_directories(tmp_path):
    assert p.path_missing_directories(tmp_path,['a'])==('a',)

def test_path_verify_destinations(tmp_path):
    assert p.path_verify_destinations(tmp_path,['a'])=={'a':tmp_path/'a'}

import pytest
from pyweb import nested_data as n

def test_require_path():
    assert n.require_path({'a':None},'a') is None


def test_require_many_paths():
    assert n.require_many_paths({'a':{'b':2}},['a.b']) == {'a.b':2}


def test_clear_path():
    assert n.clear_path({'a':1},'a') == {'a':None}


def test_increment_path():
    assert n.increment_path({'a':2},'a',3) == {'a':5}


def test_toggle_path():
    assert n.toggle_path({'a':False},'a') == {'a':True}


def test_extend_path():
    assert n.extend_path({'a':[1]},'a',[2]) == {'a':[1,2]}


def test_pop_path_item():
    source={'a':[1,2]}; assert n.pop_path_item(source,'a') == (2,{'a':[1]}); assert source == {'a':[1,2]}


def test_merge_path():
    assert n.merge_path({'a':{'b':1}},'a',{'c':2}) == {'a':{'b':1,'c':2}}


def test_path_changes():
    assert n.path_changes({'a':1,'b':2},{'a':True,'c':3}) == {'added':('c',),'removed':('b',),'changed':('a',)}


def test_compare_and_replace_path():
    assert n.compare_and_replace_path({'a':1},'a',1,2) == {'a':2}
    with pytest.raises(ValueError):
        n.compare_and_replace_path({'a':1},'a',True,2)

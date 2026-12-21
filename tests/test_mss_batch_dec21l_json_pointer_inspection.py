from pyweb import json_serialization as m
import pytest

doc={'items':[{'id':1},{'id':2}],'a/b':None}

def test_pointer_child():
    assert m.pointer_child('/items','a/b') == '/items/a~1b'

def test_pointer_is_ancestor():
    assert m.pointer_is_ancestor('/items','/items/0') and not m.pointer_is_ancestor('/item','/items')

def test_pointer_get_or():
    assert m.pointer_get_or(doc,'/missing',3) == 3

def test_pointer_children():
    assert m.pointer_children(doc,'/items') == ('/items/0','/items/1')

def test_pointer_type():
    assert m.pointer_type(doc,'/a~1b') == 'null'

def test_pointer_select():
    assert m.pointer_select(doc,['/items/1/id','/a~1b']) == {'/items/1/id':2,'/a~1b':None}

def test_pointer_missing():
    assert m.pointer_missing(doc,['/x','/items']) == ('/x',)

def test_pointer_siblings():
    assert m.pointer_siblings(doc,'/items/0') == ('/items/1',)

def test_pointer_walk():
    assert list(m.pointer_walk({'a':[1]})) == ['', '/a', '/a/0']

def test_pointer_leaf_paths():
    assert m.pointer_leaf_paths({'a':[], 'b':1}) == ('/a','/b')

def test_budget():
    with pytest.raises(ValueError): list(m.pointer_walk(doc,maximum=1))

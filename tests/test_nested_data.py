import pytest
from pyweb.nested_data import *
D={'a':{'b':1,'c':None}}

def test_get_path():
    assert get_path(D,'a.b')==1

def test_has_path():
    assert has_path(D,'a.c')

def test_set_path():
    assert set_path(D,'a.b',2)['a']['b']==2 and D['a']['b']==1

def test_forget_path():
    assert not has_path(forget_path(D,'a.b'),'a.b')

def test_pull_path():
    assert pull_path(D,'a.b')[0]==1

def test_only_paths():
    assert only_paths(D,['a.b'])=={'a':{'b':1}}

def test_except_paths():
    assert except_paths(D,['a.c'])=={'a':{'b':1}}

def test_flatten_paths():
    assert flatten_paths(D)=={'a.b':1,'a.c':None}

def test_expand_paths():
    assert expand_paths({'a.b':1})=={'a':{'b':1}}

def test_merge_deep():
    assert merge_deep(D,{'a':{'d':3}})['a']['b']==1

def test_default_path():
    assert default_path(D,'a.c',9)==D

def test_rename_path():
    assert rename_path(D,'a.b','x')['x']==1

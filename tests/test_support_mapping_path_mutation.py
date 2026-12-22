from pyweb.support_mapping_path_mutation import *

def test_path_get():
    assert path_get({'a':{'b':2}},'a.b') == 2


def test_path_exists():
    assert path_exists({'a':None},'a') == True


def test_path_set():
    assert path_set({},'a.b',2) == {'a':{'b':2}}


def test_path_remove():
    assert path_remove({'a':{'b':2}},'a.b') == {'a':{}}


def test_path_default():
    assert path_default({'a':None},'a',2) == {'a':None}


def test_path_update():
    assert path_update({'a':2},'a',lambda x:x+1) == {'a':3}


def test_path_select():
    assert path_select({'a':{'b':2}},['a.b','x']) == {'a.b':2}


def test_path_reject():
    assert path_reject({'a':1,'b':2},['a']) == {'b':2}


def test_path_rename():
    assert path_rename({'a':1},'a','b') == {'b':1}


def test_path_require():
    assert path_require({'a':None},'a') == None

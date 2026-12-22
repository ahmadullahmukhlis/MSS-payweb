from pyweb.support_topological_layers import *

def test_dependency_layers():
    assert dependency_layers({'a':['b'],'b':[]}) == [('b',),('a',)]


def test_dependency_order():
    assert dependency_order({'a':['b'],'b':[]}) == ['b','a']


def test_dependency_cycle():
    assert dependency_cycle({'a':['a']}) == True


def test_dependency_roots():
    assert dependency_roots({'a':['b']}) == {'b'}


def test_dependency_leaves():
    assert dependency_leaves({'a':['b']}) == {'a'}


def test_dependency_reverse():
    assert dependency_reverse({'a':['b']}) == {'a':set(),'b':{'a'}}


def test_dependency_closure():
    assert dependency_closure({'a':['b'],'b':['c']},'a') == {'b','c'}


def test_dependency_dependents():
    assert dependency_dependents({'a':['b']},'b') == {'a'}


def test_dependency_depth():
    assert dependency_depth({'a':['b']}) == 2


def test_dependency_width():
    assert dependency_width({'a':[],'b':[]}) == 2

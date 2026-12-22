from pyweb.validation_json_pointer_contract import *

def test_pointer_escape():
    assert pointer_escape('a/b~c') == 'a~1b~0c'


def test_pointer_unescape():
    assert pointer_unescape('~01') == '~1'


def test_pointer_tokens():
    assert pointer_tokens('/a~1b/0') == ['a/b','0']


def test_pointer_build():
    assert pointer_build(['a/b','0']) == '/a~1b/0'


def test_pointer_resolve():
    assert pointer_resolve({'a':[3]},'/a/0') == 3


def test_pointer_exists():
    assert pointer_exists({'x':None},'/x') == True


def test_pointer_parent():
    assert pointer_parent('/a/b') == '/a'


def test_pointer_leaf():
    assert pointer_leaf('/a~1b') == 'a/b'


def test_pointer_is_ancestor():
    assert pointer_is_ancestor('/a','/ab') == False


def test_pointer_join():
    assert pointer_join('/a','b/c') == '/a/b~1c'

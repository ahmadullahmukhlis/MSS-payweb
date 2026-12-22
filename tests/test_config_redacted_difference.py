from pyweb.config_redacted_difference import *

def test_config_added():
    assert config_added({}, {'a':1}) == [('a',)]


def test_config_removed():
    assert config_removed({'a':1},{}) == [('a',)]


def test_config_changed():
    assert config_changed({'a':1},{'a':2}) == [('a',)]


def test_config_unchanged():
    assert config_unchanged({'a':1},{'a':1}) == [('a',)]


def test_config_diff():
    assert config_diff({'a':1},{'a':2}) == {'added':[],'removed':[],'changed':[('a',)]}


def test_config_diff_count():
    assert config_diff_count({'a':1},{'b':2}) == 2


def test_config_equal():
    assert config_equal({'a':1},{'a':1}) == True


def test_config_diff_under():
    assert config_diff_under({'a':{'b':1}},{'a':{'b':2}},['a']) == {'added':[],'removed':[],'changed':[('a','b')]}


def test_config_require_unchanged():
    assert config_require_unchanged({'a':1},{'a':1},[('a',)]) == None


def test_config_diff_groups():
    assert config_diff_groups({'a':1},{'b':2}) == ['a','b']

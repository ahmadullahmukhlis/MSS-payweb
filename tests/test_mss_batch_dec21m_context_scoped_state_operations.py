from pyweb import request_context as m
import pytest

def test_count():
    with m.isolated(a=1,b=None):
        assert m.count()==2

def test_has_all():
    with m.isolated(a=1,b=None):
        assert m.has_all('a','b')

def test_has_any():
    with m.isolated(a=1,b=None):
        assert m.has_any('a','c')

def test_missing_keys():
    with m.isolated(a=1,b=None):
        assert m.missing_keys('a','c')==('c',)

def test_set_defaults():
    with m.isolated(a=1,b=None):
        assert m.set_defaults({'a':9,'c':3})==('c',) and m.get('a')==1

def test_swap():
    with m.isolated(a=1,b=None):
        assert m.swap('a',5)==1 and m.get('a')==5

def test_compare_and_set():
    with m.isolated(a=1,b=None):
        assert m.compare_and_set('a',1,4) and m.get('a')==4

def test_pull_selected():
    with m.isolated(a=1,b=None):
        assert m.pull_selected('a','c')=={'a':1} and not m.contains('a')

def test_require_all():
    with m.isolated(a=1,b=None):
        assert m.require_all('a','b')=={'a':1,'b':None}

def test_is_empty():
    with m.isolated(a=1,b=None):
        assert not m.is_empty()

def test_restore_after_exception():
    with m.isolated(a=1):
        with pytest.raises(RuntimeError):
            with m.bind(a=2):
                m.swap('a',3)
                raise RuntimeError()
        assert m.get('a')==1

from pyweb import cache_namespace as m
import pytest

def test_scoped_key_batch():
    assert m.scoped_key_batch('a',[['x'],['y']])==(m.scoped_key('a','x'),m.scoped_key('a','y'))

def test_scoped_key_mapping():
    assert m.scoped_key_mapping('a',{'x':['y']})=={'x':m.scoped_key('a','y')}

def test_is_scoped_key():
    assert m.is_scoped_key(m.scoped_key('a','x'))

def test_require_scoped_key():
    assert m.require_scoped_key(m.scoped_key('a'))==m.scoped_key('a')

def test_scoped_key_matches():
    assert m.scoped_key_matches(m.scoped_key('a','x'),'a','x')

def test_scoped_key_versions():
    assert len(set(m.scoped_key_versions('a',['x'],[1,2]).values()))==2

def test_scoped_key_factory():
    assert m.scoped_key_factory('a',version=2)('x')==m.scoped_key('a','x',version=2)

def test_scoped_key_digest():
    assert len(m.scoped_key_digest(m.scoped_key('a')))==64

def test_scoped_key_unique_batch():
    assert len(m.scoped_key_unique_batch('a',[['x'],['y']]))==2

def test_scoped_key_partition():
    assert 0<=m.scoped_key_partition([m.scoped_key('a')],4)[m.scoped_key('a')]<4

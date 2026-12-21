from pyweb import validation_mapping_keys as m
import pytest

def test_missing_keys():
    assert m.missing_keys({'a':1},['a','b'])==('b',)

def test_unexpected_keys():
    assert m.unexpected_keys({'a':1,'b':2},['a'])==('b',)

def test_present_keys():
    assert m.present_keys({'b':1,'a':2},['a','c'])==('a',)

def test_null_keys():
    assert m.null_keys({'a':None},['a','b'])==('a',)

def test_mapping_has_any():
    assert m.mapping_has_any({'a':None},['a','b'])

def test_mapping_has_all():
    assert m.mapping_has_all({'a':None},['a'])

def test_mapping_has_none():
    assert m.mapping_has_none({'a':None},['b'])

def test_mapping_only():
    assert m.mapping_only({'a':1,'b':2},['b'])=={'b':2}

def test_mapping_without():
    assert m.mapping_without({'a':1,'b':2},['b'])=={'a':1}

def test_key_coverage():
    assert m.key_coverage({'a':1,'b':2},required=['a','c'],optional=['b'])=={'required_present':('a',),'optional_present':('b',),'missing':('c',),'unexpected':()}

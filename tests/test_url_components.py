import pytest
from pyweb.url_components import *

def test_query_pairs():
    assert query_pairs('/x?a=1&a=2')==[('a','1'),('a','2')]

def test_query_values():
    assert query_values('/x?a=1&a=2','a')==['1','2']

def test_append_query():
    assert append_query('/x?a=1',a=2)=='/x?a=1&a=2'

def test_replace_query():
    assert replace_query('/x?a=1',a=2)=='/x?a=2'

def test_remove_query():
    assert remove_query('/x?a=1&b=2','a')=='/x?b=2'

def test_without_fragment():
    assert without_fragment('/x#y')=='/x'

def test_with_fragment():
    assert with_fragment('/x','a b')=='/x#a%20b'

def test_encode_segment():
    assert encode_segment('a/b')=='a%2Fb'

def test_decode_segment():
    assert decode_segment('a%2Fb')=='a/b'

def test_origin():
    assert origin('https://example.com:443/a')=='https://example.com'

def test_same_origin():
    assert same_origin('https://example.com/a','https://example.com/b')

def test_relative_target():
    assert relative_target('/a?b=2')=='/a?b=2'

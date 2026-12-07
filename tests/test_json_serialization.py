import pytest
from pyweb.json_serialization import *

def test_json_default():
    assert json_default(Decimal('1.20'))=='1.20'

def test_dumps():
    assert dumps({'x':1})=='{"x":1}'

def test_loads():
    assert loads('[1]')==[1]

def test_canonical_json():
    assert canonical_json({'b':2,'a':1})=='{"a":1,"b":2}'

def test_json_digest():
    assert len(json_digest({'a':1}))==64

def test_pretty_json():
    assert '\n' in pretty_json({'a':1})

def test_json_clone():
    assert json_clone({'x':[1]})=={'x':[1]}

def test_json_equal():
    assert json_equal({'a':1,'b':2},{'b':2,'a':1})

def test_json_lines():
    assert json_lines([1,2])=='1\n2\n'

def test_parse_lines():
    assert parse_lines('1\n2')==[1,2]

def test_encode_binary():
    assert encode_binary(b'a')=='YQ=='

def test_decode_binary():
    assert decode_binary('YQ==')==b'a'

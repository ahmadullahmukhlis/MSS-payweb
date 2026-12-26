import pytest
from pyweb.config_hex_values import *
def test_value():
    assert hex_value("FF")==b"\xff"
    with pytest.raises(ValueError): hex_value("f f")
def test_format(): assert hex_format(b"\xff")=="ff"
def test_length(): assert hex_length("00ff")==2
def test_bounds(): assert hex_bounds("ff",1,2)==b"\xff"
def test_normalize(): assert hex_normalize("AA")=="aa"
def test_concat(): assert hex_concat("aa","bb")=="aabb"
def test_slice(): assert hex_slice("aabbcc",1,2)=="bb"
def test_equal(): assert hex_equal("AA","aa")
def test_xor(): assert hex_xor("ff","0f")=="f0"
def test_fields(): assert hex_fields({"a":"00"})=={"a":b"\x00"}

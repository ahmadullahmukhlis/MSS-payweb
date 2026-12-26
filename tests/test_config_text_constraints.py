import pytest
from pyweb.config_text_constraints import *
def test_value():
    assert text_value("abc",maximum=3)=="abc"
    with pytest.raises(ValueError): text_value("a\n")
def test_nonempty():
    with pytest.raises(ValueError): text_nonempty("")
def test_trim(): assert text_trim(" a ")=="a"
def test_nfc(): assert text_nfc("e\u0301")=="é"
def test_ascii():
    with pytest.raises(ValueError): text_ascii("é")
def test_bytes():
    assert text_byte_bounds("é",2)=="é"
    with pytest.raises(ValueError): text_byte_bounds("é",1)
def test_prefix(): assert text_prefix("abc","a")=="abc"
def test_suffix(): assert text_suffix("abc","c")=="abc"
def test_choice(): assert text_choice("b",["a","b"])=="b"
def test_fields(): assert text_fields({"a":"x"})=={"a":"x"}

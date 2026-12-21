import pytest
from pyweb import csv_records as c

def test_difference(): assert c.header_difference(["a","b"],["b","c"]) == {"missing":("c",),"unexpected":("a",)}
def test_read_header():
    assert c.read_records_with_header("b,a\n2,1\n",["a","b"]) == [{"b":"2","a":"1"}]
    with pytest.raises(ValueError): c.read_records_with_header("b,a\n",["a","b"],exact_order=True)
def test_nonblank(): assert c.nonblank_records([{"a":" "},{"a":0}]) == [{"a":0}]
def test_numbers(): assert c.row_numbers([{"a":1}]) == [(2,{"a":1})]
def test_duplicates(): assert c.duplicate_keys([{"a":1},{"a":1}],["a"]) == {(1,):[3]}
def test_index():
    assert c.index_records([{"a":1}],["a"]) == {(1,):{"a":1}}
    with pytest.raises(ValueError): c.index_records([{"a":1},{"a":1}],["a"])
def test_nonblank_validation(): assert c.require_nonblank([{"a":" "},{"a":0}],["a"]) == {2:("a",)}
def test_normalize():
    assert c.normalize_headers([" A ","B"]) == ("a","b")
    with pytest.raises(ValueError): c.normalize_headers(["A","a"])
def test_reorder(): assert tuple(c.reorder_columns([{"a":1,"b":2}],["b","a"])[0]) == ("b","a")
def test_size(): assert c.csv_byte_size([{"a":"é"}],["a"]) == len("a\r\né\r\n".encode())

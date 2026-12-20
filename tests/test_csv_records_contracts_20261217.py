import pytest
from pyweb import csv_records as c

@pytest.mark.parametrize("header", ["name", b"name", ["a","a"], [" "], []])
def test_invalid_header(header):
    with pytest.raises(ValueError):
        c.validate_header(header)

def test_generator_header():
    assert c.validate_header(iter(["a","b"])) == ("a","b")

def test_generator_duplicate_header():
    with pytest.raises(ValueError):
        c.validate_header(iter(["a","a"]))

def test_safe_export_protects_header():
    assert c.read_rows(c.safe_export([{"=name":"x"}], ["=name"])) == [["'=name"],["x"]]

def test_safe_export_protects_values():
    assert c.read_rows(c.safe_export([{"a":"=1+1"}], ["a"])) == [["a"],["'=1+1"]]

def test_safe_export_generator():
    assert c.read_rows(c.safe_export(iter([{"a":"x"}]), iter(["a"]))) == [["a"],["x"]]

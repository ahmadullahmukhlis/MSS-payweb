import pytest
from pyweb import url_components as m

def test_strict_query_pairs():
    assert m.strict_query_pairs("/x?a=1&a=2")==[("a","1"),("a","2")]

def test_unique_query():
    with pytest.raises(ValueError):
        m.unique_query("/x?a=1&a=2")

def test_query_without_empty():
    assert m.query_without_empty("/x?a=&b=2")=="/x?b=2"

def test_sorted_query():
    assert m.sorted_query("/x?z=1&a=2")=="/x?a=2&z=1"

def test_select_query():
    assert m.select_query("/x?a=1&b=2",["b"])=="/x?b=2"

def test_query_counts():
    assert m.query_counts("/x?a=1&a=2")=={"a":2}

def test_require_query():
    assert m.require_query("/x?a=1","a")=="1"

def test_path_and_query():
    assert m.path_and_query("https://example.com/a?x=1#b")=="/a?x=1"

def test_origin_allowed():
    assert m.origin_allowed("https://EXAMPLE.com:443/a",["https://example.com"])

def test_without_query():
    assert m.without_query("/x?a=1#b")=="/x#b"

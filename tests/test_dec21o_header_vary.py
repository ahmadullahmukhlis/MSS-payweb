import pytest
from pyweb import header_vary as v
def test_fields(): assert v.vary_fields("Accept, ACCEPT, Origin") == ("accept","origin")
def test_varies(): assert v.varies_on("*","Origin") and not v.varies_on("Accept","Origin")
def test_wildcard(): assert v.vary_is_wildcard("Origin, *")
def test_equal(): assert v.vary_equal("Accept, Origin","origin,accept")
def test_missing(): assert v.vary_missing("Accept",["Origin","Accept"]) == ("origin",)
def test_remove(): assert v.remove_vary("Accept,Origin","ACCEPT") == "origin"
def test_union(): assert v.vary_equal(v.vary_union("Accept","Origin"),"Accept,Origin")
def test_intersection(): assert v.vary_intersection("*","Origin") == "origin"
def test_key():
    assert v.vary_cache_key("Accept",{"ACCEPT":"json"}) == (("accept",("json",)),)
    with pytest.raises(ValueError): v.vary_cache_key("Accept",{"Accept":"a","accept":"b"})
def test_matches():
    assert v.vary_matches("Accept",{"Accept":"a"},{"accept":"a"})
    assert not v.vary_matches("*",{}, {}) and not v.vary_matches("Accept",{},{"Accept":""})

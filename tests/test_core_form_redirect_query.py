import pytest
from pyweb.http_form_redirect import *
def test_mapping():
    assert form_redirect_query_mapping({"a":["1","2"]})==(("a","1"),("a","2"))
def test_merge():
    assert form_redirect_merge_query([("a","old"),("b","2")],{"a":"new"})==(("b","2"),("a","new"))
def test_response():
    assert form_redirect_mapping_response("/x",{"a":"1"}).headers["location"]=="/x?a=1"
def test_remove():
    assert form_redirect_remove_query([("a","1")],["a"])==()
def test_require():
    with pytest.raises(ValueError):form_redirect_require_query([],["a"])

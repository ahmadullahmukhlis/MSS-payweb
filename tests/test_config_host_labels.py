import pytest
from pyweb.config_host_labels import *
def test_host():
    assert hostname("API.Example.org")=="api.example.org"
    with pytest.raises(ValueError): hostname("a..org")
def test_labels(): assert host_labels("a.org")==("a","org")
def test_depth(): assert host_depth("a.b.org")==3
def test_parent(): assert host_parent("a.org")=="org"
def test_under(): assert host_under("a.example.org","example.org") and not host_under("badexample.org","example.org")
def test_child(): assert host_child("example.org","api")=="api.example.org"
def test_relative(): assert host_relative("a.b.org","b.org")=="a"
def test_allowed(): assert host_allowed("A.org",["a.org"])
def test_common(): assert host_common_parent("a.b.org","c.b.org")=="b.org"
def test_fields(): assert host_fields({"host":"A.org"})=={"host":"a.org"}

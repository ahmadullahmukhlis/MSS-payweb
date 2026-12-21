import pytest
from pyweb.macro_registry import Macros

def one(): return 1
def two(): return 2
def registry(): return Macros().register("a",one)
def test_count(): assert registry().count() == 1
def test_snapshot():
    r=registry(); r.snapshot().clear(); assert r.has("a")
def test_missing(): assert registry().missing("a","b","b") == ("b",)
def test_clone():
    r=registry(); r.clone().clear(); assert r.has("a")
def test_select(): assert registry().register("b",two).select("b").names() == ("b",)
def test_rename():
    r=registry().rename("a","b"); assert r.resolve("b") is one and not r.has("a")
def test_forget_many(): assert registry().forget_many("a","a","b") == 1
def test_compare_and_replace():
    r=registry(); assert not r.compare_and_replace("a",two,one)
    assert r.compare_and_replace("a",one,two) and r.resolve("a") is two
def test_resolve_or(): assert registry().resolve_or("b",two) is two
def test_merge():
    r=registry(); other=Macros().register("a",two).register("b",one)
    with pytest.raises(ValueError): r.merge(other)
    assert not r.has("b") and r.merge(other,replace=True).resolve("a") is two

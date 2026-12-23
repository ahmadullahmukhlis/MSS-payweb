import pytest
from pyweb.macro_registry import Macros

def test_registry_operations():
    def add(a,b=1):
        return a+b
    def double(a):
        return a*2
    registry = Macros().register_many({"add":add,"double":double})
    assert registry.has_all("add","double")
    assert not registry.has_all("add","missing")
    assert registry.has_any("missing","add")
    assert registry.resolve_many("add","double") == {"add":add,"double":double}
    with pytest.raises(KeyError):
        registry.replace_many({"add":double,"missing":add})
    assert registry.resolve("add") is add
    old = registry.clone()
    registry.replace_many({"add":double})
    assert registry.difference(old) == {"added":(),"removed":(),"changed":("add",)}
    assert not registry.compare_and_forget("add",add)
    assert registry.compare_and_forget("add",double)
    assert registry.excluding("double").count() == 0
    assert str(old.signature("add")) == "(a, b=1)"
    assert old.bind_arguments("add",2,b=3).arguments == {"a":2,"b":3}
    assert old.call_if_registered("missing",default=7) == 7
    assert old.call_if_registered("add",2) == 3

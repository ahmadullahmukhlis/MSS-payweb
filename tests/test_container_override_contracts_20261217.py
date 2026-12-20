import pytest
from pyweb import testing_container_binding_overrides as m
from pyweb.container import Container
def container():
    c=Container();c.instance("a",1);return c

def test_override_binding():
    c=container()
    with m.override_binding(c,"a",2):assert c.resolve("a")==2
    assert c.resolve("a")==1

def test_override_existing():
    with pytest.raises(KeyError):
        with m.override_existing(container(),{"missing":1}):pass

def test_override_new():
    c=container()
    with m.override_new(c,{"b":2}):assert c.resolve("b")==2
    assert not c.bound("b")

def test_override_factory():
    c=container()
    with m.override_factory(c,"b",lambda x:x.resolve("a")+1):assert c.resolve("b")==2

def test_assert_resolves():
    assert m.assert_resolves(container(),"a",1)==1

def test_assert_same_instance():
    c=Container();x=object();c.instance("a",x);assert m.assert_same_instance(c,"a") is x

def test_assert_distinct_instances():
    c=Container();c.bind("a",lambda _:object());a,b=m.assert_distinct_instances(c,"a");assert a is not b

def test_assert_missing_binding():
    assert m.assert_missing_binding(container(),"b")

def test_assert_lifetime():
    assert m.assert_lifetime(container(),"a","instance")

def test_assert_scope_isolated():
    c=Container();c.scoped("a",lambda _:object());a,b=m.assert_scope_isolated(c,"a");assert a is not b

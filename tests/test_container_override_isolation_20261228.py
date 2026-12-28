import pytest
from pyweb.container import Container
from pyweb import core_container_context_override as m

def test_cached_singleton_rebuilt_with_override():
    root=Container();root.instance("mail","real")
    root.singleton("service",lambda c:c.resolve("mail"))
    assert root.resolve("service")=="real"
    with m.isolated_container(root,{"mail":"fake"}) as child:
        assert child.resolve("service")=="fake"
    assert root.resolve("service")=="real"

def test_explicit_inheritance_policy():
    root=Container();root.singleton("obj",lambda _:object())
    first=root.resolve("obj")
    with m.isolated_container(root,{},inherit_instances=True) as child:
        assert child.resolve("obj") is first

def test_preflight_invalid_override():
    with pytest.raises(ValueError):
        with m.isolated_container(Container(),[("a",1)]):pass

def test_factory_override_lifetime():
    root=Container()
    c=m.container_override_factories(root,{"x":lambda _:object()},lifetime="singleton")
    assert c.resolve("x") is c.resolve("x")
    assert not root.bound("x")

def test_mixed_scope_and_conflicts():
    root=Container()
    with pytest.raises(ValueError):
        with m.container_override_scope(root,instances={"a":1},scoped={"a":lambda _:1}):pass
    with m.container_override_scope(root,instances={"a":1},scoped={"b":lambda c:[c.resolve("a")]}) as c:
        assert c.resolve("b") is c.resolve("b")
        assert c.resolve("b")==[1]
    assert not root.bound("a")

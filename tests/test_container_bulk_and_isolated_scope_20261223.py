import pytest
from pyweb.container import Container

@pytest.fixture
def container():
    return Container()


def test_instance_many(container):
    assert container.instance_many({"a": 1, "b": 2}).resolve_many(["a","b"]) == {"a": 1, "b": 2}

def test_bind_many(container):
    assert container.bind_many({"a": lambda c: 1}, singleton=True).resolve("a") == 1

def test_unbind_many(container):
    assert container.instance_many({"a": 1}).unbind_many(["a", "b"]) == ("a",)

def test_resolve_optional_many(container):
    assert container.instance_many({"a": 1}).resolve_optional_many(["a","b"], default=0) == {"a": 1, "b": 0}

def test_resolve_first_bound(container):
    assert container.instance_many({"b": 2}).resolve_first_bound(["a", "b"]) == 2

def test_resolve_in_scope(container):
    assert container.bind_many({"a": lambda c: 1}, scoped=True).resolve_in_scope("a") == 1

def test_call_in_scope(container):
    assert container.call_in_scope(lambda: 3) == 3

def test_warm_singletons(container):
    assert container.bind_many({"a": lambda c: 1}, singleton=True).warm_singletons(["a"]) == {"a": 1}

def test_evict_singletons(container):
    assert container.bind_many({"a": lambda c: 1}, singleton=True).warm_singletons(["a"]) == {"a": 1} and container.evict_singletons(["a"]) == ("a",)

def test_require_lifetime(container):
    assert container.instance_many({"a": 1}).require_lifetime("a", "instance") is container

def test_scope_isolation(container):
    container.scoped("a", lambda c: object())
    with container.scope():
        first = container.resolve("a")
        assert container.resolve_in_scope("a") is not first
        assert container.resolve("a") is first

def test_bulk_preflight(container):
    with pytest.raises(ValueError):
        container.bind_many({"a": lambda c: 1, "b": 2})
    assert not container.bound("a")

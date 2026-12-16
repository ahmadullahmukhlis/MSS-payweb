import pytest
from pyweb.container import Container

@pytest.fixture
def container():
    c=Container()
    c.instance("a",1)
    c.singleton("b",lambda _:2)
    return c

def test_bound_any(container):
    assert container.bound_any(["a","c"])
    assert not container.bound_any(["c"])

def test_missing(container):assert container.missing_keys(["a","c"])==("c",)

def test_lifetimes(container):assert container.lifetimes(["a","b"])=={"a":"instance","b":"singleton"}

def test_unresolved(container):
    assert container.unresolved_keys()==("b",)
    container.resolve("b")
    assert container.unresolved_keys()==()

def test_by_lifetime(container):assert container.keys_by_lifetime("singleton")==("b",)

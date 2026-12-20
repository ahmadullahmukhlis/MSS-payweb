import pytest
from types import SimpleNamespace
from pyweb.container import Container
from pyweb.container_service_dependency import resolve_service
def request(c):return SimpleNamespace(app=SimpleNamespace(container=c))

def test_required():
    c=Container();c.instance('a',1);assert resolve_service('a')(request(c))==1

def test_missing_required():
    with pytest.raises(KeyError):resolve_service('a')(request(Container()))

def test_optional_missing():
    assert resolve_service('a',optional=True,default=7)(request(Container()))==7

def test_optional_bound():
    c=Container();c.instance('a',None);assert resolve_service('a',optional=True,default=7)(request(c)) is None

def test_factory_error():
    c=Container();c.bind('a',lambda _:{}['inner'])
    with pytest.raises(KeyError):resolve_service('a',optional=True)(request(c))

def test_scoped():
    c=Container();c.scoped('a',lambda _:object())
    with c.scope():assert resolve_service('a')(request(c)) is resolve_service('a')(request(c))

def test_scope_required():
    c=Container();c.scoped('a',lambda _:1)
    with pytest.raises(RuntimeError):resolve_service('a',optional=True)(request(c))

def test_missing_container():
    with pytest.raises(RuntimeError):resolve_service('a')(request(None))

def test_unhashable():
    with pytest.raises(ValueError):resolve_service([])

def test_invalid_optional():
    with pytest.raises(ValueError):resolve_service('a',optional=1)

import pytest
from pyweb import deployment_service_provider_contract as m
from pyweb.container import Container
from types import SimpleNamespace
def container():
    c=Container();c.instance("settings",object());c.scoped("request",lambda c:object());return c

def test_validate_contract():
    with pytest.raises(ValueError):m.validate_contract({"x":["unknown"]})

def test_binding_snapshot():
    assert m.binding_snapshot(container(),{"missing":["instance"]})=={"missing":None}

def test_binding_report():
    assert m.binding_report(container(),{"request":["singleton"]})["mismatched"]==("request",)

def test_require_binding_contract():
    with pytest.raises(RuntimeError):m.require_binding_contract(container(),{"missing":["instance"]})

def test_merge_binding_contracts():
    assert m.merge_binding_contracts({"x":["instance","singleton"]},{"x":["singleton"]})=={"x":("singleton",)}

def test_binding_changes():
    assert m.binding_changes(container(),Container(),{"request":["scoped"]})=={"request":("scoped",None)}

def test_lifetime_counts():
    assert m.lifetime_counts(m.binding_report(container(),{"request":["scoped"]}))=={"scoped":1}

def test_RequiredLifetimes():
    m.RequiredLifetimes({"request":["scoped"]}).boot(SimpleNamespace(container=container()))

def test_select_contract():
    assert m.select_contract({"a":["instance"],"b":["scoped"]},["b"])=={"b":("scoped",)}

def test_binding_fleet_report():
    assert not m.binding_fleet_report({"a":Container()},{"settings":["instance"]})["ready"]

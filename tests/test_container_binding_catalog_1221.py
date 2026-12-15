from unittest.mock import Mock
from pyweb.container import Container

def test_binding_catalog_does_not_run_factories():
    container=Container()
    factory=Mock()
    container.bind("worker",factory,scoped=True)
    container.bind("service",factory,singleton=True)
    container.instance("settings",None)
    snapshot=container.catalog()
    assert snapshot=={"worker":"scoped","service":"singleton","settings":"instance"}
    container.unbind("worker")
    assert "worker" in snapshot
    assert "worker" not in container.catalog()
    factory.assert_not_called()

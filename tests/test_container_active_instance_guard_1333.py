import pytest
from pyweb.container import Container

def test_factory_cannot_publish_conflicting_instance():
    c=Container()
    def factory(container):
        container.instance("service",42)
        return 1
    c.bind("service",factory,singleton=True)
    with pytest.raises(RuntimeError):c.resolve("service")
    assert not c.resolved("service")
    c.instance("service",3)
    assert c.resolve("service")==3

from pyweb.container import Container
from pyweb.container_service_aliases import Aliases

def test_alias():
    c=Container()
    c.instance("service",42)
    a=Aliases(c)
    a.bind("alias","service")
    assert a.resolve("alias")==42

import pytest
from pyweb.core import Application,ServiceProvider
from pyweb.core_provider_dependency_order import ordered_providers
def test_order():
    class A(ServiceProvider):
        def register(self,c):c.instance("a",1)
    class B(ServiceProvider):
        requires=(A,)
        def register(self,c):c.instance("b",c.resolve("a")+1)
    app=Application(providers=ordered_providers([B(),A()]))
    assert app.container.resolve("b")==2
    with pytest.raises(ValueError):ordered_providers([B()])

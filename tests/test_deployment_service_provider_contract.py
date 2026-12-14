import pytest
from pyweb.core import Application,ServiceProvider
from pyweb.deployment_service_provider_contract import RequiredBindings
class Example(ServiceProvider):
    def register(self,container):container.bind("service",lambda c:42)
def test_contract():
    app=Application(providers=[RequiredBindings("service"),Example()])
    assert app.container.resolve("service")==42
    with pytest.raises(RuntimeError):Application(providers=[RequiredBindings("missing")])

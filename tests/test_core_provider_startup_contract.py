import pytest
from pyweb.core import Application,ServiceProvider
from pyweb.core_provider_startup_contract import ServiceContract
class ExampleProvider(ServiceProvider):
    def register(self,container):container.instance("sample",42)
def test_contract():
    app=Application(providers=[ExampleProvider(),ServiceContract({"sample":int})])
    assert app.container.resolve("sample")==42
    with pytest.raises(TypeError):Application(providers=[ExampleProvider(),ServiceContract({"sample":str})])

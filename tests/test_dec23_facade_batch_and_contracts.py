import asyncio
import pytest
from pyweb.container import Container
from pyweb.service_facade import ServiceFacade


class Service:
    def __init__(self):
        self.calls = []
    def add(self, a, b=1):
        self.calls.append((a,b))
        return a+b
    async def double(self, value):
        return value*2


def test_facade_contract():
    container = Container()
    service = Service()
    container.instance("service", service)
    facade = ServiceFacade(container, "service", methods=["add","double"])
    assert facade.supports_all(["add","double"])
    assert facade.missing_methods(["add","unknown"]) == ("unknown",)
    restricted = facade.restrict(["add"])
    assert restricted.methods() == ("add",)
    assert facade.interface_report()["valid"]
    assert facade.require_interface() is facade
    assert facade.call_if_supported("unknown", default=7) == 7
    assert facade.call_if_supported("add", 2) == 3
    assert facade.call_many([("add",(2,),{}),("add",(3,),{"b":4})]) == (3,7)
    assert asyncio.run(facade.call_many_async([("double",(3,),{}),("add",(4,),{})])) == (6,5)
    assert str(facade.method_signature("add")) == "(a, b=1)"
    assert facade.bind_arguments("add", 3, b=4).arguments == {"a":3,"b":4}
    before = list(service.calls)
    with pytest.raises(AttributeError):
        facade.call_many([("add",(5,),{}),("unknown",(),{})])
    assert service.calls == before
    with pytest.raises(ValueError):
        restricted.restrict(["double"])
    with pytest.raises(TypeError):
        facade.bind_arguments("add")

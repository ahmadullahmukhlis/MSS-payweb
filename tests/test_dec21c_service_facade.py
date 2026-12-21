import asyncio
import pytest
from pyweb.container import Container
from pyweb.service_facade import ServiceFacade
class Service:
    def __init__(self,value): self.value=value
    def get(self): return self.value
    async def fetch(self): return self.value

def facade():
    c=Container();c.instance('svc',Service(1))
    return ServiceFacade(c,'svc',methods=['get','fetch'])

def test_methods(): assert facade().methods()==('get','fetch')
def test_supports(): assert not facade().supports('__dict__')
def test_bound(): assert facade().bound()
def test_overridden():
    f=facade()
    with f.using(Service(2)): assert f.overridden()
    assert not f.overridden()
def test_resolve(): assert facade().resolve().value==1
def test_method():
    with pytest.raises(AttributeError): facade().method('__dict__')
def test_call(): assert facade().call('get')==1
def test_call_async(): assert asyncio.run(facade().call_async('fetch'))==1
def test_using():
    f=facade()
    with f.using(Service(2)): assert f.call('get')==2
    assert f.call('get')==1
def test_without_override():
    f=facade()
    with f.using(Service(2)):
        with f.without_override(): assert f.call('get')==1
        assert f.call('get')==2

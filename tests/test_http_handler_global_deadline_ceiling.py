import pytest
from pyweb.http_handler_deadline import HandlerDeadline,deadline_for

async def app(scope,receive,send):pass

def test_global_ceiling():
    routes={("GET","/a"):60,("POST","/b"):2}
    middleware=HandlerDeadline(app,default=30,routes=routes,ceiling=10)
    assert middleware.default==10
    assert deadline_for({"method":"GET","path":"/a"},middleware.routes,middleware.default)==10
    assert deadline_for({"method":"POST","path":"/b"},middleware.routes,middleware.default)==2
    assert routes[("GET","/a")]==60
    with pytest.raises(ValueError):HandlerDeadline(app,ceiling=True)

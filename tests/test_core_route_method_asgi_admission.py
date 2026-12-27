import asyncio
import pytest
from pyweb.http_method_policy_dependency import RouteMethodMiddleware

async def app(scope,receive,send):
    await send({"type":"http.response.start","status":200,"headers":[]})

@pytest.mark.parametrize("method,path,kind,head,enabled,status",[
    ("GET","/x","http",False,True,200),
    ("POST","/x","http",False,True,405),
    ("HEAD","/x","http",True,True,200),
    ("HEAD","/x","http",False,True,405),
    ("POST","/other","http",False,True,200),
    ("POST","/x","http",False,False,200),
    ("POST","/x","websocket",False,True,200)])
def test_middleware(method,path,kind,head,enabled,status):
    async def run():
        rows=[]
        async def send(m):rows.append(m)
        await RouteMethodMiddleware(app,routes={"/x":["GET"]},head_with_get=head,enabled=enabled)({"type":kind,"method":method,"path":path},None,send)
        assert rows[0]["status"]==status
        if status==405:
            assert dict(rows[0]["headers"])[b"allow"]==b"GET"
            assert dict(rows[0]["headers"])[b"cache-control"]==b"no-store"
    asyncio.run(run())

def test_invalid_path():
    with pytest.raises(ValueError):RouteMethodMiddleware(app,routes={"/x?y":["GET"]})
def test_immutable():
    routes={"/x":["GET"]}
    m=RouteMethodMiddleware(app,routes=routes)
    routes["/x"].append("POST")
    assert m.routes["/x"]==("GET",)
def test_install():
    from fastapi import FastAPI
    from pyweb.http_method_policy_dependency import install_route_method_policy
    a=FastAPI()
    assert install_route_method_policy(a,routes={"/x":["GET"]}) is a

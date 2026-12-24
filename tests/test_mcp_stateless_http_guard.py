import httpx
import asyncio
import pytest
from starlette.responses import JSONResponse
from pyweb.mcp_stateless_http_guard import StatelessMCPGuard

TOKEN="synthetic_token"
ORIGIN="https://mcp.example.test"
BROWSER="https://app.example.test"

async def app(scope,receive,send):
    body=await receive()
    assert not any(k==b"authorization" for k,v in scope["headers"])
    response=JSONResponse({"principal":scope["state"]["mcp_principal"],"body":body["body"].decode()},
                          headers={"Cache-Control":"public"})
    await response(scope,receive,send)

def guard(**options):
    return StatelessMCPGuard(app,origin=ORIGIN,resolve=lambda t:"user" if t==TOKEN else None,
        authorize=lambda principal,method:method=="POST",allowed_origins=[BROWSER],**options)

def test_admitted_request_and_private_response():
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=guard()),base_url=ORIGIN) as client:
            r=await client.post("/",content=b"hello",headers={"Authorization":"Bearer "+TOKEN,"Origin":BROWSER})
            assert r.status_code==200 and r.json()=={"principal":"user","body":"hello"}
            assert r.headers["cache-control"]=="no-store"
    asyncio.run(run())

@pytest.mark.parametrize("headers,status",[
    ({},401),({"Authorization":"Bearer incorrect"},401),
    ({"Authorization":"Bearer "+TOKEN,"Origin":"https://foreign.test"},403),
    ({"Authorization":"Bearer "+TOKEN,"Host":"foreign.test"},403),
    ({"Authorization":"Bearer "+TOKEN,"Mcp-Session-Id":"old"},400),
])
def test_denied_before_application(headers,status):
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=guard()),base_url=ORIGIN) as client:
            r=await client.post("/",headers=headers)
            assert r.status_code==status
            assert r.headers["cache-control"]=="no-store"
    asyncio.run(run())

def test_duplicate_credentials_and_size():
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=guard(max_bytes=4)),base_url=ORIGIN) as client:
            headers=[("Authorization","Bearer "+TOKEN)]*2
            assert (await client.post("/",headers=headers)).status_code==401
            assert (await client.post("/",content=b"12345",headers={"Authorization":"Bearer "+TOKEN})).status_code==413
            assert (await client.get("/",headers={"Authorization":"Bearer "+TOKEN})).status_code==403
    asyncio.run(run())

def test_insecure_scheme_denied():
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=guard()),base_url="http://mcp.example.test") as client:
            assert (await client.post("/",headers={"Authorization":"Bearer "+TOKEN})).status_code==403
    asyncio.run(run())

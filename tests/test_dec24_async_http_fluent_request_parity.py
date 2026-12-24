import asyncio
import httpx
import pytest
from pyweb.http_client_async import AsyncServiceHttp

def test_method_helpers_and_body_forwarding():
    async def run():
        seen=[]
        def handler(req):
            seen.append((req.method,req.url.path,req.content))
            return httpx.Response(200,json={"ok":True})
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as raw:
            http=AsyncServiceHttp("https://example.test",client=raw)
            for name in ("get","head","options","delete"):
                assert (await getattr(http,name)("/items")).status_code==200
            for name in ("post","put","patch"):
                assert (await getattr(http,name)("/items",json={"x":1})).status_code==200
            assert [v[0] for v in seen]==["GET","HEAD","OPTIONS","DELETE","POST","PUT","PATCH"]
            assert all(v[1]=="/items" for v in seen)
            assert all(v[2]==b'{"x":1}' for v in seen[-3:])
    asyncio.run(run())

def test_checked_status_and_json_shapes():
    async def run():
        def handler(req):
            if req.url.path=="/error":return httpx.Response(403,json={})
            if req.url.path=="/array":return httpx.Response(200,json=[1,2])
            return httpx.Response(200,json={"ok":True})
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as raw:
            http=AsyncServiceHttp("https://example.test",client=raw)
            assert (await http.request_checked("GET","/object")).status_code==200
            assert await http.get_object("/object")=={"ok":True}
            assert await http.get_array("/array")==[1,2]
            with pytest.raises(ValueError):await http.get_object("/array")
            with pytest.raises(ValueError):await http.get_array("/object")
            with pytest.raises(httpx.HTTPStatusError):await http.request_checked("GET","/error")
    asyncio.run(run())

def test_helpers_retain_origin_policy():
    async def run():
        def handler(req):pytest.fail("unexpected outbound request")
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as raw:
            http=AsyncServiceHttp("https://example.test",client=raw)
            with pytest.raises(ValueError):await http.get("https://other.test")
    asyncio.run(run())

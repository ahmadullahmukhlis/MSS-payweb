import asyncio
import httpx
import pytest
from pyweb.testing_async_http_transport import AsyncHttpFake
def test_script():
    async def run():
        async with AsyncHttpFake() as fake:
            fake.respond("POST","/items",status=201,json={"id":1})
            response=await fake.client.post("/items",json={"name":"a"},headers={"X-Test":"yes"})
            assert response.json()=={"id":1}
            fake.assert_requested("POST","/items")
            fake.assert_json("POST","/items",{"name":"a"})
            fake.assert_header("POST","/items","X-Test","yes")
            fake.assert_consumed()
    asyncio.run(run())
def test_error():
    async def run():
        async with AsyncHttpFake() as fake:
            fake.fail("GET","/x",httpx.ConnectError("test"))
            with pytest.raises(httpx.ConnectError):await fake.client.get("/x")
    asyncio.run(run())

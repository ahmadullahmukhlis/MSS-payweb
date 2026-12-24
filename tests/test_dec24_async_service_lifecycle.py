import asyncio
import httpx
import pytest
from pyweb.http_client_async import AsyncServiceHttp

def test_owner_context_closes_client_on_exception():
    async def run():
        service=AsyncServiceHttp("https://example.com")
        with pytest.raises(RuntimeError,match="failure"):
            async with service as entered:
                assert entered is service
                raise RuntimeError("failure")
        assert service.client.is_closed
        await service.close()
        with pytest.raises(RuntimeError,match="closed"):
            async with service:
                pass
    asyncio.run(run())

def test_borrowed_context_does_not_close_client():
    async def run():
        async with httpx.AsyncClient() as client:
            async with AsyncServiceHttp("https://example.com",client=client):
                pass
            assert not client.is_closed
    asyncio.run(run())

def test_fluent_options_are_isolated():
    async def run():
        async with AsyncServiceHttp("https://example.com",headers={"Authorization":"Bearer abc"}) as root:
            child=root.without_headers("authorization").accept_json()
            assert "authorization" not in child.headers
            assert root.headers["authorization"]=="Bearer abc"
            assert child.headers["accept"]=="application/json"
            assert child.accept_text().headers["accept"]=="text/plain"
            with pytest.raises(ValueError):
                child.without_headers("bad header")
            await child.close()
            assert not root.client.is_closed
    asyncio.run(run())

def test_text_and_byte_limits():
    async def run():
        def respond(request):
            return httpx.Response(200,content="é".encode())
        async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
            service=AsyncServiceHttp("https://example.com",client=client)
            assert await service.get_text("/data")=="é"
            assert await service.get_bytes("/data",maximum=2)=="é".encode()
            with pytest.raises(ValueError,match="budget"):
                await service.get_bytes("/data",maximum=1)
            with pytest.raises(UnicodeDecodeError):
                await service.get_text("/data",encoding="ascii")
            with pytest.raises(ValueError):
                await service.get_text("/data",encoding="invalid")
    asyncio.run(run())

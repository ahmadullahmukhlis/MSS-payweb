import asyncio
import pytest
from pyweb.frontend_asset_cache_policy import AssetCachePolicy

@pytest.mark.parametrize("request_headers,response_headers,expected", [
    ([], [], True),
    ([(b"authorization", b"Bearer token")], [], False),
    ([(b"cookie", b"session=value")], [], False),
    ([(b"range", b"bytes=0-1")], [], False),
    ([], [(b"vary", b"Cookie")], False),
    ([], [(b"set-cookie", b"session=value")], False),
])
def test_cache_eligibility(request_headers, response_headers, expected):
    messages = []
    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": response_headers})
    async def send(message):
        messages.append(message)
    async def receive():
        return {}
    scope = {"type": "http", "method": "GET", "path": "/assets/main-12345678.js", "headers": request_headers}
    asyncio.run(AssetCachePolicy(app)(scope, receive, send))
    assert (b"cache-control" in dict(messages[0]["headers"])) is expected

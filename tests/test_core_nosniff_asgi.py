import asyncio
import pytest
from starlette.responses import Response
from pyweb.http_content_type_options import *
def test_raw():
    assert nosniff_raw_headers([(b"X-Content-Type-Options",b"bad"),(b"x-content-type-options",b"bad")])==[(b"x-content-type-options",b"nosniff")]
def test_response():
    assert nosniff_response(Response()).headers["x-content-type-options"]=="nosniff"
@pytest.mark.parametrize("enabled,kind,expected",[(True,"http",True),(False,"http",False),(True,"websocket",False)])
def test_middleware(enabled,kind,expected):
    async def run():
        rows=[]
        async def app(scope,receive,send):await send({"type":"http.response.start","headers":[]})
        async def send(m):rows.append(m)
        await NosniffMiddleware(app,enabled=enabled)({"type":kind},None,send)
        assert bool(rows[0]["headers"])==expected
    asyncio.run(run())

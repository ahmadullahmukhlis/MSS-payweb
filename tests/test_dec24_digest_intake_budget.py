import asyncio
import pytest
from pyweb.http_content_digest_middleware import (
    ContentDigestMiddleware, DigestIntakeTimeout, read_verified_body, request_digest, digest_methods,
)
from pyweb.http_content_digest_sha256 import digest_header

def scope(body=b"abc"):
    return {"type":"http","method":"POST","headers":[
        (b"content-digest",digest_header(body).encode()),(b"content-length",str(len(body)).encode())]}

@pytest.mark.parametrize("headers",[
    [(b"x",b"v")]*1025, [(b"x",b"a"*65536)], [("x",b"v")], [(b"x",)],
    [(b"content-digest",b"x"),(b"Content-Digest",b"x")],
])
def test_header_admission(headers):
    with pytest.raises(ValueError):
        request_digest(headers)

def test_single_pass_header_snapshot():
    async def receive():
        return {"type":"http.request","body":b"abc"}
    row=scope()
    row["headers"]=iter(row["headers"])
    assert asyncio.run(read_verified_body(row,receive))==b"abc"

def test_transport_timeout_propagates():
    async def receive():
        raise TimeoutError("transport unavailable")
    with pytest.raises(TimeoutError,match="transport unavailable"):
        asyncio.run(read_verified_body(scope(),receive))

def test_deadline_rejects_without_dispatch():
    async def run():
        sent=[]
        async def receive():
            await asyncio.sleep(1)
        async def app(*args):
            pytest.fail("Must not dispatch")
        async def send(message):
            sent.append(message)
        await ContentDigestMiddleware(app,seconds=.001)(scope(),receive,send)
        assert sent[0]["status"]==408
        assert (b"cache-control",b"no-store") in sent[0]["headers"]
    asyncio.run(run())

def test_message_budget():
    async def receive():
        return {"type":"http.request","body":b"","more_body":True}
    with pytest.raises(OverflowError):
        asyncio.run(read_verified_body(scope(),receive,max_messages=2))

def test_bad_digest_never_reaches_app():
    async def run():
        sent=[]
        async def receive():
            return {"type":"http.request","body":b"xyz"}
        async def app(*args):
            pytest.fail("Must not dispatch")
        async def send(message):
            sent.append(message)
        await ContentDigestMiddleware(app)(scope(),receive,send)
        assert sent[0]["status"]==400
    asyncio.run(run())

def test_method_policy_is_bounded():
    with pytest.raises(ValueError):
        digest_methods(iter(["POST"]*17))
    with pytest.raises(ValueError):
        digest_methods("POST")

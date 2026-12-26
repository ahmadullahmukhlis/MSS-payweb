import asyncio
import pytest
from starlette.requests import Request
from pyweb.oauth import form
from pyweb.oauth_form_intake import decode_oauth_form,read_oauth_form

TYPE=(b"content-type",b"application/x-www-form-urlencoded")

def request(body=b"grant_type=client_credentials",headers=None,messages=None):
    queue=iter(messages if messages is not None else [{"type":"http.request","body":body,"more_body":False}])
    async def receive():return next(queue)
    return Request({"type":"http","method":"POST","path":"/oauth/token","headers":headers if headers is not None else [TYPE]},receive)

def test_shared_form():
    assert asyncio.run(form(request(b"scope=read+write&state=a%2Bb")))=={"scope":"read write","state":"a+b"}

def test_strict_unicode():
    assert decode_oauth_form(b"state=%C3%A9")=={"state":"é"}
    for raw in (b"state=%FF",b"state=%GG",b"state=%",b"state=%00",b"state=%0D%0A"):
        with pytest.raises(ValueError):decode_oauth_form(raw)

def test_duplicate_decoded_names():
    with pytest.raises(ValueError):decode_oauth_form(b"scope=read&%73cope=write")

def test_fields_and_byte_budget():
    for raw in (b"x"*16385,b"&".join(b"k%d=v"%i for i in range(17)),b"bad%20name=x",b"invalid"):
        with pytest.raises(ValueError):decode_oauth_form(raw)

def test_media_admission():
    for headers in ([],[TYPE,TYPE],[(b"content-type",b"application/x-www-form-urlencoded; charset=latin-1")],
                    [TYPE,(b"content-encoding",b"gzip")]):
        with pytest.raises(ValueError):asyncio.run(form(request(headers=headers)))

def test_content_length_mismatch():
    for headers in ([TYPE,(b"content-length",b"1")],[TYPE,(b"content-length",b"100000")],
                    [TYPE,(b"content-length",b"1"),(b"transfer-encoding",b"chunked")]):
        with pytest.raises(ValueError):asyncio.run(form(request(headers=headers)))

def test_chunk_budget():
    messages=[{"type":"http.request","body":b"","more_body":True}]*1024
    with pytest.raises(ValueError):asyncio.run(form(request(messages=messages)))

def test_disconnect():
    with pytest.raises(ValueError):asyncio.run(form(request(messages=[{"type":"http.disconnect"}])))

def test_timeout():
    async def slow():
        await asyncio.sleep(1)
        return {"type":"http.request","body":b"x=1","more_body":False}
    req=Request({"type":"http","headers":[TYPE]},slow)
    with pytest.raises(ValueError):asyncio.run(read_oauth_form(req,timeout=.001))

def test_cached_body():
    async def read():
        req=request(b"scope=read")
        assert await form(req)=={"scope":"read"}
        assert await form(req)=={"scope":"read"}
    asyncio.run(read())

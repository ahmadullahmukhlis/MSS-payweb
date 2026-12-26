import asyncio
import hashlib
import httpx
import pytest
from pyweb.http_client_origin_policy import OriginPolicy
from pyweb.http_async_staged_download import staged_download,staged_download_report,publish_staged_download,publish_authorized_staged_download

URL="https://example.test/file"
DATA=b"hello"
DIGEST=hashlib.sha256(DATA).hexdigest()
POLICY=OriginPolicy(["https://example.test"])

def run(fn,*,handler=None,url=URL,**options):
    async def main():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler or (lambda r:httpx.Response(200,content=DATA)))) as c:
            return await fn(c,POLICY,url,**{"expected":DIGEST,**options})
    return asyncio.run(main())

class Disk:
    def __init__(self):self.writes=[]
    def put_stream(self,name,chunks,**opts):self.writes.append((name,b"".join(chunks),opts))

def test_stage_lifetime():
    async def main(c,p,u,**options):
        async with staged_download(c,p,u,**options) as (f,r):
            assert f.read()==DATA and r["bytes"]==5
        assert f.closed
    run(main)

def test_report():
    assert run(staged_download_report)=={"bytes":5,"sha256":DIGEST}

def test_publish():
    d=Disk()
    assert run(publish_staged_download,disk=d,name="file")["bytes"]==5
    assert d.writes==[("file",DATA,{"max_bytes":5,"overwrite":False})]

def test_digest_no_publication():
    d=Disk()
    with pytest.raises(ValueError,match="digest"):
        run(publish_staged_download,disk=d,name="file",expected="0"*64)
    assert not d.writes

def test_limit():
    with pytest.raises(ValueError,match="budget"):run(staged_download_report,maximum=4)

def test_origin():
    with pytest.raises(PermissionError):
        run(staged_download_report,url="https://other.test/file",handler=lambda r:pytest.fail("network"))

def test_redirect():
    with pytest.raises(ValueError,match="complete"):
        run(staged_download_report,handler=lambda r:httpx.Response(302,headers={"Location":URL}))

def test_encoding():
    with pytest.raises(ValueError,match="encoded"):
        run(staged_download_report,handler=lambda r:httpx.Response(200,headers={"Content-Encoding":"br"},stream=httpx.ByteStream(DATA)))

def test_authorization():
    with pytest.raises(PermissionError):
        run(publish_authorized_staged_download,disk=Disk(),name="file",actor="a",authorize=lambda *a:False,handler=lambda r:pytest.fail("network"))

def test_large_budget_and_chunking():
    d=Disk()
    run(publish_staged_download,disk=d,name="file",maximum=128*1024*1024,chunk_size=2)
    assert d.writes[0][1]==DATA

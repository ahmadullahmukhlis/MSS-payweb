import pytest
import httpx,hashlib
from pyweb import http_download_to_disk as m
P=m.OriginPolicy(['https://example.test'])
DIGEST=hashlib.sha256(b'abc').hexdigest()
class Disk:
    def __init__(self):self.data={}
    def put_stream(self,name,chunks,*,max_bytes,overwrite):
        raw=b''.join(chunks)
        if name in self.data and not overwrite:raise FileExistsError(name)
        self.data[name]=raw
        return name
def client(response):
    return httpx.Client(transport=httpx.MockTransport(lambda r:response))

def test_download_limits():
    with pytest.raises(ValueError):m.download_limits(0)

def test_download_expected():
    assert m.download_expected(DIGEST.upper())==DIGEST

def test_download_request():
    with pytest.raises(PermissionError):m.download_request(P,'https://other.test/x')

def test_download_response_metadata():
    assert m.download_response_metadata(httpx.Response(200,headers={'content-length':'3'}),10)['declared']==3

def test_verified_download_chunks():
    assert b''.join(m.verified_download_chunks(httpx.Response(200,content=b'abc'),expected=DIGEST))==b'abc'

def test_open_download():
    with client(httpx.Response(302,headers={'location':'https://other.test'})) as c:
        with pytest.raises(ValueError):
            with m.open_download(c,P,'https://example.test/x'):pass

def test_download_verified():
    with client(httpx.Response(200,content=b'abc')) as c:assert m.download_verified(c,P,'https://example.test/x',expected=DIGEST)==b'abc'

def test_download_to_disk():
    d=Disk()
    with client(httpx.Response(200,content=b'abc')) as c:m.download_to_disk(c,P,'https://example.test/x',d,'file',expected=DIGEST)
    assert d.data['file']==b'abc'

def test_download_authorized():
    with pytest.raises(PermissionError):m.download_authorized(None,P,'https://example.test/x',Disk(),'file',actor='u',authorize=lambda *a:False,expected=DIGEST)

def test_download_report():
    with client(httpx.Response(200,content=b'abc')) as c:assert m.download_report(c,P,'https://example.test/x',expected=DIGEST)=={'bytes':3,'sha256':DIGEST}

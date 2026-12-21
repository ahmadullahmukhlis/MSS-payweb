import hashlib
from io import BytesIO
class S:
    def put_stream(self,name,chunks,**options): return b''.join(chunks)

from pyweb.storage_upload_digest_validation import upload_bytes_manifest, upload_expected_manifest, upload_matches, upload_require_bytes, upload_stage, upload_authorized, upload_batch_stage, upload_batch_report, upload_stream_chunks, upload_stream_verified

def test_upload_bytes_manifest():
    d=hashlib.sha256(b'a').hexdigest()
    assert upload_bytes_manifest(b'a')['bytes']==1


def test_upload_expected_manifest():
    d=hashlib.sha256(b'a').hexdigest()
    assert upload_expected_manifest(d,1)['sha256']==d


def test_upload_matches():
    d=hashlib.sha256(b'a').hexdigest()
    assert upload_matches(b'a',{'bytes':1,'sha256':d})


def test_upload_require_bytes():
    d=hashlib.sha256(b'a').hexdigest()
    assert upload_require_bytes(b'a',{'bytes':1,'sha256':d})==b'a'


def test_upload_stage():
    d=hashlib.sha256(b'a').hexdigest()
    assert upload_stage([b'a'],{'bytes':1,'sha256':d})==b'a'


def test_upload_authorized():
    d=hashlib.sha256(b'a').hexdigest()
    assert upload_authorized(S(), 'a',[b'a'],{'bytes':1,'sha256':d},actor=1,authorize=lambda *a:True)==b'a'


def test_upload_batch_stage():
    d=hashlib.sha256(b'a').hexdigest()
    assert upload_batch_stage([('a',[b'a'],{'bytes':1,'sha256':d})])=={'a':b'a'}


def test_upload_batch_report():
    d=hashlib.sha256(b'a').hexdigest()
    assert upload_batch_report([('a',[b'a'],{'bytes':1,'sha256':d})])['bytes']==1


def test_upload_stream_chunks():
    d=hashlib.sha256(b'a').hexdigest()
    assert tuple(upload_stream_chunks(BytesIO(b'ab'),chunk_size=1))==(b'a',b'b')


def test_upload_stream_verified():
    d=hashlib.sha256(b'a').hexdigest()
    assert upload_stream_verified(BytesIO(b'a'),{'bytes':1,'sha256':d})==b'a'

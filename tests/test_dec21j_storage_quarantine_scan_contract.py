import hashlib
from io import BytesIO
class S:
    def put_stream(self,key,chunks,**options):return b''.join(chunks)

from pyweb.storage_quarantine_ingest import scan_manifest_validate, scan_bytes_manifest, scan_manifest_matches, scan_manifest_require, scan_all, scan_with_manifest, scan_ingest_new, scan_ingest_manifest, scan_batch_prepare, scan_batch_report

def test_scan_manifest_validate():
    m={'bytes':1,'sha256':hashlib.sha256(b'x').hexdigest()}
    assert scan_manifest_validate(m)==m


def test_scan_bytes_manifest():
    m={'bytes':1,'sha256':hashlib.sha256(b'x').hexdigest()}
    assert scan_bytes_manifest(b'x')==m


def test_scan_manifest_matches():
    m={'bytes':1,'sha256':hashlib.sha256(b'x').hexdigest()}
    assert scan_manifest_matches(b'x',m)


def test_scan_manifest_require():
    m={'bytes':1,'sha256':hashlib.sha256(b'x').hexdigest()}
    assert scan_manifest_require(b'x',m)==b'x'


def test_scan_all():
    m={'bytes':1,'sha256':hashlib.sha256(b'x').hexdigest()}
    assert scan_all(lambda p:True,lambda p:False)(None) is False


def test_scan_with_manifest():
    m={'bytes':1,'sha256':hashlib.sha256(b'x').hexdigest()}
    assert scan_with_manifest(BytesIO(b'x'),lambda p:True,m)[0]==b'x'


def test_scan_ingest_new():
    m={'bytes':1,'sha256':hashlib.sha256(b'x').hexdigest()}
    assert scan_ingest_new(BytesIO(b'x'),S(),'x',lambda p:True,actor=1,authorize=lambda *a:True)==m


def test_scan_ingest_manifest():
    m={'bytes':1,'sha256':hashlib.sha256(b'x').hexdigest()}
    assert scan_ingest_manifest(BytesIO(b'x'),S(),'x',lambda p:True,m,actor=1,authorize=lambda *a:True)==m


def test_scan_batch_prepare():
    m={'bytes':1,'sha256':hashlib.sha256(b'x').hexdigest()}
    assert scan_batch_prepare([('x',BytesIO(b'x'))],lambda p:True)['x'][1]==m


def test_scan_batch_report():
    m={'bytes':1,'sha256':hashlib.sha256(b'x').hexdigest()}
    assert scan_batch_report([('x',BytesIO(b'x'))],lambda p:True)['bytes']==1

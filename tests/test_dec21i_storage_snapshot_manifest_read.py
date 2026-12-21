import hashlib
from io import BytesIO
class S:
    def open_read(self,name): return BytesIO(b'a')

from pyweb.storage_verified_read_snapshot import snapshot_entry, snapshot_expected, read_manifest_entry, read_manifest_text, snapshot_manifest_budget, read_manifest_batch, snapshot_batch_metadata, snapshot_verified_response, snapshot_compare_entry, snapshot_manifest_digest

def test_snapshot_entry():
    e={'size':1,'sha256':hashlib.sha256(b'a').hexdigest()}
    assert snapshot_entry(S(),'a')['size']==1


def test_snapshot_expected():
    e={'size':1,'sha256':hashlib.sha256(b'a').hexdigest()}
    assert snapshot_expected(e)==e


def test_read_manifest_entry():
    e={'size':1,'sha256':hashlib.sha256(b'a').hexdigest()}
    assert read_manifest_entry(S(),'a',e)==b'a'


def test_read_manifest_text():
    e={'size':1,'sha256':hashlib.sha256(b'a').hexdigest()}
    assert read_manifest_text(S(),'a',e)=='a'


def test_snapshot_manifest_budget():
    e={'size':1,'sha256':hashlib.sha256(b'a').hexdigest()}
    assert snapshot_manifest_budget({'a':e})=={'a':e}


def test_read_manifest_batch():
    e={'size':1,'sha256':hashlib.sha256(b'a').hexdigest()}
    assert read_manifest_batch(S(),{'a':e},actor=1,authorize=lambda *a:True)=={'a':b'a'}


def test_snapshot_batch_metadata():
    e={'size':1,'sha256':hashlib.sha256(b'a').hexdigest()}
    assert snapshot_batch_metadata(S(),['a'])=={'a':e}


def test_snapshot_verified_response():
    e={'size':1,'sha256':hashlib.sha256(b'a').hexdigest()}
    assert snapshot_verified_response(S(),'a',e,actor=1,authorize=lambda *a:True).body==b'a'


def test_snapshot_compare_entry():
    e={'size':1,'sha256':hashlib.sha256(b'a').hexdigest()}
    assert snapshot_compare_entry(S(),'a',e)


def test_snapshot_manifest_digest():
    e={'size':1,'sha256':hashlib.sha256(b'a').hexdigest()}
    assert len(snapshot_manifest_digest({'a':e}))==64

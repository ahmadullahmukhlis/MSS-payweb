from pyweb.storage_workflows import *
import pytest
@pytest.fixture
def disk(tmp_path):
    d=LocalStorage(tmp_path);d.put("a",b"abc");return d

def test_storage_digest_record(disk):
    assert storage_digest_record(disk,"a")["size"]==3

def test_storage_require_digest(disk):
    assert storage_require_digest(disk,"a",hashlib.sha256(b"abc").hexdigest())["size"]==3

def test_storage_put_verified(disk):
    assert storage_put_verified(disk,"b",[b"ab",b"c"],expected=hashlib.sha256(b"abc").hexdigest())==3

def test_storage_copy_verified(disk):
    assert storage_copy_verified(disk,"a",disk,"b")==3

def test_storage_json_strict(disk):
    assert (disk.put("j",b'{"a":1}'),storage_json_strict(disk,"j"))[1]=={"a":1}

def test_storage_json_canonical(disk):
    assert storage_json_canonical(disk,"j",{"a":1})==7

def test_storage_line_iter(disk):
    assert list(storage_line_iter(disk,"a"))==["abc"]

def test_storage_jsonl_iter(disk):
    assert (disk.put("j",b'{"a":1}\n{"a":2}\n'),list(storage_jsonl_iter(disk,"j")))[1]==[{"a":1},{"a":2}]

def test_storage_put_jsonl(disk):
    assert storage_put_jsonl(disk,"j",[{"a":1}])==8

def test_storage_verify_manifest(disk):
    assert storage_verify_manifest(disk,{"a":hashlib.sha256(b"abc").hexdigest()})["a"]["size"]==3

import pytest
from pyweb import file_integrity as f

@pytest.mark.parametrize("digest", [None, 1, b"abc", "é", ""])
def test_malformed_digest(digest):
    assert not f.verify_bytes(b"test",digest)

def test_missing_file_manifest(tmp_path):
    assert not f.verify_manifest([{"path":str(tmp_path/"missing"),"size":1,"sha256":"x"}])

def test_missing_manifest_field():
    assert not f.verify_manifest([{}])

def test_invalid_size_type(tmp_path):
    p=tmp_path/"f"
    p.write_bytes(b"x")
    assert not f.verify_manifest([{"path":str(p),"size":True,"sha256":f.digest_file(p)}])

def test_correct_manifest(tmp_path):
    p=tmp_path/"f"
    p.write_bytes(b"x")
    assert f.verify_manifest(f.file_manifest([p]))

def test_verified_read_rejects_non_ascii_digest(tmp_path):
    p=tmp_path/"f"
    p.write_bytes(b"x")
    with pytest.raises(ValueError):
        f.read_verified(p,"é")

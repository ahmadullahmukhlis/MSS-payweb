import hashlib
import pytest
from pyweb.filesystem_atomic_write import atomic_write_verified,atomic_stream_verified,atomic_create_verified

def test_digest_required(tmp_path):
    path=tmp_path/"file"
    path.write_bytes(b"original")
    with pytest.raises(ValueError):atomic_write_verified(path,b"new",None)
    with pytest.raises(ValueError):atomic_stream_verified(path,[b"new"],None)
    with pytest.raises(ValueError):atomic_create_verified(tmp_path/"new",[b"new"],None)
    assert path.read_bytes()==b"original"
    assert not (tmp_path/"new").exists()
    digest=hashlib.sha256(b"new").hexdigest()
    assert atomic_write_verified(path,b"new",digest)==3
    assert path.read_bytes()==b"new"

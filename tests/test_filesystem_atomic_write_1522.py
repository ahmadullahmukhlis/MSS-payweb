import pytest
from pyweb.filesystem_atomic_write import atomic_write
def test_write(tmp_path):
    p=tmp_path/"file"
    assert atomic_write(p,b"abc")==3
    assert p.read_bytes()==b"abc"
    assert atomic_write(p,b"")==0
    with pytest.raises(ValueError): atomic_write(p,b"abc",maximum=2)
    assert p.read_bytes()==b""

import pytest
from pyweb.config_secret_file import read_secret_file
def test_secret(tmp_path):
    p=tmp_path/"secret"
    p.write_bytes(b"abc\n")
    assert read_secret_file(p)=="abc"
    p.write_bytes(b"abc\r\n")
    assert read_secret_file(p)=="abc"
    with pytest.raises(ValueError): read_secret_file(p,maximum=2)
    p.write_bytes(b"")
    with pytest.raises(ValueError): read_secret_file(p)
    p.write_bytes(b"a\x00b")
    with pytest.raises(ValueError): read_secret_file(p)

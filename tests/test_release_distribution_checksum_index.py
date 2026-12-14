import hashlib,pytest
from pyweb.release_distribution_checksum_index import distribution_checksums
def test_checksums(tmp_path):
    with pytest.raises(ValueError):distribution_checksums(tmp_path)
    (tmp_path/"demo.whl").write_bytes(b"test")
    assert distribution_checksums(tmp_path)=={"demo.whl":hashlib.sha256(b"test").hexdigest()}

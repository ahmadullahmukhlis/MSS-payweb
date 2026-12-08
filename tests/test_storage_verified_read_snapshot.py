import hashlib,pytest
from pyweb.filesystem import Storage
from pyweb.storage_verified_read_snapshot import verified_read
def test_read(tmp_path):
    disk=Storage(tmp_path)
    disk.put("item",b"abc")
    digest=hashlib.sha256(b"abc").hexdigest()
    assert verified_read(disk,"item",digest)==b"abc"
    with pytest.raises(ValueError):verified_read(disk,"item",digest,max_bytes=2)
    with pytest.raises(ValueError):verified_read(disk,"item","0"*64)

import hashlib
import pytest
from pyweb.filesystem import Storage

def test_manifest_verification(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", b"a")
    storage.put("b", b"b")
    expected = {name: {"size":1, "sha256":hashlib.sha256(b"a").hexdigest()} for name in ("a","b","c")}
    assert storage.verify_manifest(expected, max_bytes=2) == {"a":"verified","b":"modified","c":"missing"}
    with pytest.raises(ValueError):
        storage.verify_manifest(expected, max_bytes=1)

@pytest.mark.parametrize("entry", [{"size":True,"sha256":"a"*64},{"size":1,"sha256":"invalid"}])
def test_invalid_manifest(tmp_path, entry):
    with pytest.raises(ValueError):
        Storage(tmp_path).verify_manifest({"a":entry})

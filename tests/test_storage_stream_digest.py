import hashlib
import pytest
from pyweb.filesystem import Storage

def test_streaming_manifest(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", b"hello")
    storage.put("empty", b"")
    assert storage.digest_manifest(["a", "empty"], max_bytes=5) == {
        "a": {"size": 5, "sha256": hashlib.sha256(b"hello").hexdigest()},
        "empty": {"size": 0, "sha256": hashlib.sha256(b"").hexdigest()}}
    with pytest.raises(ValueError):
        storage.digest_manifest(["a"], max_bytes=4)
    assert storage.get("a") == b"hello"

@pytest.mark.parametrize("names", [[], ["a", "./a"], ["../a"], "a"])
def test_invalid_manifest(tmp_path, names):
    with pytest.raises(ValueError):
        Storage(tmp_path).digest_manifest(names)

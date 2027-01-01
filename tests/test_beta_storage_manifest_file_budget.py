import pytest
from pyweb.filesystem import Storage


def test_manifest_per_file_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", b"ab")
    storage.put("b", b"cd")
    manifest = storage.digest_manifest(["a", "b"], max_bytes=4, max_file_bytes=2)
    assert manifest == storage.digest_manifest(["a", "b"])
    assert storage.verify_manifest(manifest, max_bytes=4, max_file_bytes=2) == {
        "a": "verified", "b": "verified"}
    with pytest.raises(ValueError, match="per-file byte budget exceeded"):
        storage.digest_manifest(["a", "b"], max_file_bytes=1)
    with pytest.raises(ValueError, match="per-file byte budget exceeded"):
        storage.verify_manifest(manifest, max_file_bytes=1)
    with pytest.raises(ValueError, match="Manifest byte budget exceeded"):
        storage.digest_manifest(["a", "b"], max_bytes=3, max_file_bytes=2)


@pytest.mark.parametrize("limit", [-1, True, 1.5])
def test_invalid_manifest_file_budget(tmp_path, limit):
    storage = Storage(tmp_path)
    with pytest.raises(ValueError, match="Invalid per-file byte budget"):
        storage.digest_manifest(["missing"], max_file_bytes=limit)
    with pytest.raises(ValueError, match="Invalid per-file byte budget"):
        storage.verify_manifest({"missing": {"size": 0, "sha256": "0" * 64}},
                                max_file_bytes=limit)


def test_manifest_zero_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("empty", b"")
    manifest = storage.digest_manifest(["empty"], max_bytes=0, max_file_bytes=0)
    assert storage.verify_manifest(manifest, max_bytes=0, max_file_bytes=0) == {
        "empty": "verified"}

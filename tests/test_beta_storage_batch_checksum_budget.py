import hashlib

import pytest
from pyweb.filesystem import Storage


def test_checksum_many_combined_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", b"ab")
    storage.put("b", b"cd")
    expected = {"b": hashlib.sha256(b"cd").hexdigest(),
                "a": hashlib.sha256(b"ab").hexdigest()}
    assert storage.checksum_many(["b", "a"]) == expected
    actual = storage.checksum_many(["b", "a"], max_bytes=4)
    assert actual == expected
    assert list(actual) == ["b", "a"]
    with pytest.raises(ValueError, match="Manifest byte budget exceeded"):
        storage.checksum_many(["b", "a"], max_bytes=3)


@pytest.mark.parametrize("budget", [-1, True, 1.5])
def test_invalid_batch_budget(tmp_path, budget):
    with pytest.raises(ValueError, match="Invalid byte limit"):
        Storage(tmp_path).checksum_many([], max_bytes=budget)


def test_empty_batch_and_empty_file(tmp_path):
    storage = Storage(tmp_path)
    storage.put("empty", b"")
    assert storage.checksum_many([], max_bytes=0) == {}
    assert storage.checksum_many(["empty"], max_bytes=0) == {
        "empty": hashlib.sha256(b"").hexdigest()}
    with pytest.raises(ValueError):
        storage.checksum_many(["empty", "./empty"], max_bytes=0)

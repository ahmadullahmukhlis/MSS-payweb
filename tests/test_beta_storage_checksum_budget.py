import hashlib

import pytest

from pyweb.filesystem import Storage


def test_checksum_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("data", b"abc")
    expected = hashlib.sha256(b"abc").hexdigest()
    assert storage.checksum("data") == expected
    assert storage.checksum("data", max_bytes=3) == expected
    assert storage.matches_checksum("data", expected.upper(), max_bytes=3)
    assert not storage.matches_checksum("data", "0" * 64, max_bytes=3)
    with pytest.raises(ValueError, match="byte limit exceeded"):
        storage.checksum("data", max_bytes=2)
    with pytest.raises(ValueError, match="byte limit exceeded"):
        storage.matches_checksum("data", expected, max_bytes=2)


@pytest.mark.parametrize("budget", [-1, True, 1.5])
def test_checksum_invalid_budget(tmp_path, budget):
    storage = Storage(tmp_path)
    storage.put("data", b"")
    with pytest.raises(ValueError):
        storage.checksum("data", max_bytes=budget)


def test_empty_checksum_zero_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("empty", b"")
    assert storage.checksum("empty", max_bytes=0) == hashlib.sha256(b"").hexdigest()

from threading import RLock
import pytest
from pyweb.filesystem import Storage
from pyweb.storage_encrypted_disk import EncryptedDisk

KEYS = {"old": b"a"*32, "new": b"b"*32}


def disk(tmp_path, **options):
    raw = Storage(tmp_path)
    return raw, EncryptedDisk(raw, KEYS, active_key="new", **options)


def test_round_trip_and_random_nonce(tmp_path):
    raw, encrypted = disk(tmp_path)
    assert encrypted.put("x", b"private") == 7
    first = raw.get("x")
    assert b"private" not in first
    assert encrypted.get("x") == b"private"
    encrypted.put("x", b"private")
    assert raw.get("x") != first
    with encrypted.open_read("x") as stream:
        assert stream.read() == b"private"


def test_tampering_and_name_binding(tmp_path):
    raw, encrypted = disk(tmp_path)
    encrypted.put("x", b"value")
    envelope = raw.get("x")
    raw.put("y", envelope)
    with pytest.raises(ValueError, match="authentication"):
        encrypted.get("y")
    raw.put("x", envelope[:-1] + bytes([envelope[-1] ^ 1]))
    with pytest.raises(ValueError, match="authentication"):
        encrypted.get("x")


def test_rotation_and_retirement(tmp_path):
    raw = Storage(tmp_path)
    old = EncryptedDisk(raw, KEYS, active_key="old")
    old.put("x", b"legacy")
    current = EncryptedDisk(raw, KEYS, active_key="new")
    assert current.key_status("x") == {"key_id":"old", "needs_rotation":True}
    assert current.rotate("x", lock=RLock())
    assert not current.rotate("x", lock=RLock())
    retired = EncryptedDisk(raw, {"new":KEYS["new"]}, active_key="new")
    assert retired.get("x") == b"legacy"


def test_namespace_binding(tmp_path):
    raw, encrypted = disk(tmp_path)
    encrypted.put("x", b"value")
    other = EncryptedDisk(raw, KEYS, active_key="new", namespace="other")
    with pytest.raises(ValueError):
        other.get("x")


def test_budget_copy_and_no_overwrite(tmp_path):
    raw, encrypted = disk(tmp_path, max_bytes=5)
    encrypted.put_stream("x", [b"ab", b"cd"])
    with pytest.raises(ValueError):
        encrypted.put_stream("x", [b"abc", b"def"])
    assert encrypted.get("x") == b"abcd"
    with pytest.raises(ValueError):
        encrypted.get_bounded("x", max_bytes=3)
    assert encrypted.copy("x","y") == 4
    assert encrypted.get("y") == b"abcd"
    with pytest.raises(FileExistsError):
        encrypted.copy("x","y")
    assert encrypted.exists("y")
    encrypted.delete("y")
    assert not encrypted.exists("y")
    with pytest.raises(ValueError):
        encrypted.put("../escape", b"x")

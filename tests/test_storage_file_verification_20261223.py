import pytest
from pyweb.filesystem import Storage

@pytest.fixture
def disk(tmp_path):
    s = Storage(tmp_path)
    s.put("a.txt", b"abcabc")
    s.put("b.txt", b"xyz")
    return s


def test_extension(disk):
    assert disk.extension("a.txt") == "txt"

def test_mime_type(disk):
    assert disk.mime_type("a.txt") == "text/plain"

def test_last_modified(disk):
    assert disk.last_modified("a.txt").utcoffset().total_seconds() == 0

def test_matches_size(disk):
    assert disk.matches_size("a.txt", 6)

def test_starts_with_bytes(disk):
    assert disk.starts_with_bytes("a.txt", b"abc")

def test_ends_with_bytes(disk):
    assert disk.ends_with_bytes("a.txt", b"abc")

def test_find_bytes(disk):
    assert disk.find_bytes("a.txt", b"bca") == 1

def test_copy_slice(disk):
    assert disk.copy_slice("a.txt", "slice.bin", 1, 3) == 3 and disk.get("slice.bin") == b"bca"

def test_concatenate_files(disk):
    assert disk.concatenate_files(["a.txt", "b.txt"], "joined.bin", max_bytes=9) == 9 and disk.get("joined.bin") == b"abcabcxyz"

def test_file_manifest(disk):
    assert disk.file_manifest(["a.txt"])["a.txt"]["size"] == 6

def test_concat_limit_is_atomic(disk):
    with pytest.raises(ValueError):
        disk.concatenate_files(["a.txt", "b.txt"], "joined.bin", max_bytes=7)
    assert not disk.exists("joined.bin")

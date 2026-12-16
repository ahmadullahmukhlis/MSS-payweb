import pytest
from pyweb.filesystem import Storage

@pytest.fixture
def disk(tmp_path):
    disk=Storage(tmp_path)
    disk.put("a",b"abc")
    disk.put("b",b"de")
    return disk

def test_total(disk):assert disk.total_size(["a","b"])==5

def test_missing(disk):assert disk.missing_files(["a","c"])==["c"]

def test_existing(disk):assert disk.existing_files(["c","a"])==["a"]

def test_text_many(disk):assert disk.get_text_many(["a","b"],max_bytes=5)=={"a":"abc","b":"de"}

def test_head(disk):assert disk.read_head("a",2)==b"ab"

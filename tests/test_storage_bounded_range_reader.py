import pytest
from pyweb.filesystem import Storage
from pyweb.storage_bounded_range_reader import read_range

def test_range(tmp_path):
    disk=Storage(tmp_path)
    disk.put("a",b"abcdef")
    assert b"".join(read_range(disk,"a",1,4,chunk_size=2))==b"bcde"
    with pytest.raises(ValueError):list(read_range(disk,"a",0,6))

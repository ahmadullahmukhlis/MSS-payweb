import pytest
from pyweb.filesystem import Storage

def test_boundary_search(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", b"x"*65535+b"abc")
    assert storage.find_bytes_streaming("a",b"abc") == 65535
    assert storage.find_bytes_streaming("a",b"abc",max_bytes=65537) == -1
    assert storage.find_bytes_streaming("a",b"x") == 0
    assert storage.find_bytes_streaming("a",b"z") == -1

@pytest.mark.parametrize("needle", [b"", "abc", b"a"*65537])
def test_invalid_needle(tmp_path,needle):
    with pytest.raises(ValueError):
        Storage(tmp_path).find_bytes_streaming("a",needle)

import pytest
from pyweb.filesystem import Storage

def test_bounded_storage_text(tmp_path):
    storage=Storage(tmp_path)
    storage.put("message","سلام".encode("utf-8"))
    assert storage.get_text("message",max_bytes=8)=="سلام"
    with pytest.raises(ValueError):storage.get_text("message",max_bytes=7)
    storage.put("invalid",bytes([255]))
    with pytest.raises(UnicodeDecodeError):storage.get_text("invalid")

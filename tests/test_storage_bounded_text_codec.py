import pytest
from pyweb.filesystem import Storage
from pyweb.storage_bounded_text_codec import TextDisk
def test_text(tmp_path):
    storage=Storage(tmp_path)
    disk=TextDisk(storage,max_bytes=8)
    disk.put("text","سلام")
    assert disk.get("text")=="سلام"
    with pytest.raises(ValueError):disk.put("text","too long text")
    assert disk.get("text")=="سلام"
    storage.put("bad",b"\xff")
    with pytest.raises(UnicodeDecodeError):disk.get("bad")

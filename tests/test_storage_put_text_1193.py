import pytest
from pyweb.filesystem import Storage

def test_put_text_is_bounded_and_atomic(tmp_path):
    storage=Storage(tmp_path)
    storage.put_text("message","سلام",max_bytes=8)
    assert storage.get_text("message")=="سلام"
    with pytest.raises(ValueError):storage.put_text("message","سلام",max_bytes=7)
    assert storage.get_text("message")=="سلام"
    with pytest.raises(FileExistsError):storage.put_text("message","new",overwrite=False)
    assert storage.get_text("message")=="سلام"

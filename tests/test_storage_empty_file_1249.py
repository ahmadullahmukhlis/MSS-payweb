import pytest
from pyweb.filesystem import Storage

def test_create_empty_preserves_existing_file(tmp_path):
    storage=Storage(tmp_path)
    storage.create_empty("nested/file")
    assert storage.get("nested/file")==b""
    storage.put("nested/file",b"original")
    with pytest.raises(FileExistsError):storage.create_empty("nested/file")
    assert storage.get("nested/file")==b"original"
    storage.create_empty("nested/file",overwrite=True)
    assert storage.get("nested/file")==b""

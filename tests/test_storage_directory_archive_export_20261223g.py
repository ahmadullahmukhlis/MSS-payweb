from io import BytesIO
from zipfile import ZipFile
import pytest
from pyweb import storage_directory_archive_export as m
class Store:
    def open_read(self,key):return BytesIO(key.encode())
def test_export():
    entries=[("a","file.txt")]
    first,manifest=m.archive_bytes(Store(),entries)
    assert first==m.archive_bytes(Store(),entries)[0]
    with ZipFile(BytesIO(first)) as z:assert z.read("file.txt")==b"a"
    assert manifest[0]["bytes"]==1
def test_invalid():
    with pytest.raises(ValueError):m.archive_path("../x")
    with pytest.raises(PermissionError):m.archive_authorize((("a","b"),),1,lambda *_:False)

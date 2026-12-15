import pytest
from pyweb.filesystem import Storage

def test_directory_presence(tmp_path):
    storage=Storage(tmp_path)
    storage.make_directory("nested")
    storage.put("file",b"x")
    assert storage.directory_exists("nested")
    assert not storage.directory_exists("file")
    assert not storage.directory_exists("missing")
    with pytest.raises(ValueError):storage.directory_exists("../outside")

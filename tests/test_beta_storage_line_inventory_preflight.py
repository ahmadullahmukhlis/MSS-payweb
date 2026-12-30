import pytest
from pyweb.filesystem import Storage


def test_scalar_line_inventories_do_not_replace_files(tmp_path):
    disk=Storage(tmp_path)
    disk.put_text("file","original")
    for invalid in ("abc",b"abc",{"key":1},None):
        with pytest.raises(ValueError,match="Expected line iterable"):
            disk.put_lines("file",invalid)
        with pytest.raises(ValueError,match="Expected record iterable"):
            disk.put_json_lines("file",invalid)
        assert disk.get_text("file")=="original"
    disk.put_lines("file",(str(i) for i in range(2)))
    assert disk.get_lines("file")==["0","1"]
    disk.put_json_lines("file",iter([{"id":1},{"id":2}]))
    assert disk.get_json_lines("file")==[{"id":1},{"id":2}]

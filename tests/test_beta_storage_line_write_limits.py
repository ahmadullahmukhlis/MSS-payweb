import pytest
from pyweb.filesystem import Storage


def test_line_write_limits_preserve_destination(tmp_path):
    storage = Storage(tmp_path)
    storage.put_lines("lines", ["old"])
    with pytest.raises(ValueError, match="Too many lines"):
        storage.put_lines("lines", ["a", "b"], max_lines=1)
    with pytest.raises(ValueError, match="Storage line exceeds budget"):
        storage.put_lines("lines", ["é"], max_line_bytes=2)
    assert storage.get_lines("lines") == ["old"]
    storage.put_lines("lines", ["é"], max_line_bytes=3, max_lines=1)
    assert storage.get_lines("lines") == ["é"]

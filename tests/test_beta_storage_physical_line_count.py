import pytest
from pyweb.filesystem import Storage


def test_blank_lines_count_toward_scan_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("records", b"\n\n1\n")
    assert list(storage.iter_json_lines("records", max_lines=3)) == [1]
    with pytest.raises(ValueError, match="Too many physical lines"):
        list(storage.iter_json_lines("records", max_lines=2))
    with pytest.raises(ValueError, match="Invalid line count budget"):
        list(storage.iter_lines("records", max_lines=True))

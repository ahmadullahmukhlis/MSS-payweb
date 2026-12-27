import pytest
from pyweb.filesystem import Storage

@pytest.mark.parametrize("separator", ["\u0085", "\u2028", "\u2029", "\v", "\f"])
def test_bulk_lines_match_streaming_lines(tmp_path, separator):
    storage = Storage(tmp_path)
    records = ["a" + separator + "b", "", "c"]
    storage.put_lines("records.txt", records)
    assert storage.get_lines("records.txt") == records
    assert list(storage.iter_lines("records.txt")) == records

@pytest.mark.parametrize("data,expected", [(b"", []), (b"\n", [""]), (b"a\r\nb\r\n", ["a", "b"]), (b"a\nb", ["a", "b"])])
def test_line_framing(tmp_path, data, expected):
    storage = Storage(tmp_path)
    storage.put("records.txt", data)
    assert storage.get_lines("records.txt") == expected
    assert list(storage.iter_lines("records.txt")) == expected

def test_bulk_line_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("records.txt", b"abc")
    with pytest.raises(ValueError):
        storage.get_lines("records.txt", max_bytes=2)

import pytest
from pyweb.filesystem import Storage

def test_line_slice_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", b"abc\ndef\n")
    expected = storage.line_slice("a", 0, 2)
    budget = sum(len(line.encode("utf-8")) for line in expected)
    assert storage.line_slice("a", 0, 2, max_bytes=budget) == expected
    with pytest.raises(ValueError):
        storage.line_slice("a", 0, 2, max_bytes=budget-1)
    with pytest.raises(ValueError):
        storage.line_slice("a", 0, 0, max_bytes=True)

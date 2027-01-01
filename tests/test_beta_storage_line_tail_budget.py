import pytest
from pyweb.filesystem import Storage

def test_line_tail_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", "first\né\nlast\n".encode())
    expected = storage.line_tail("a", 2)
    budget = sum(len(line.encode("utf-8")) for line in expected)
    assert storage.line_tail("a", 2, max_bytes=budget) == expected
    with pytest.raises(ValueError):
        storage.line_tail("a", 2, max_bytes=budget-1)
    assert storage.line_tail("a", 0, max_bytes=0) == []

import pytest
from pyweb.filesystem import Storage

def test_line_head_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", "é\nabc\n".encode())
    expected = storage.line_head("a", 2)
    budget = sum(len(line.encode("utf-8")) for line in expected)
    assert storage.line_head("a", 2, max_bytes=budget) == expected
    with pytest.raises(ValueError):
        storage.line_head("a", 2, max_bytes=budget-1)
    with pytest.raises(ValueError):
        storage.line_head("a", 0, max_bytes=True)
    assert storage.line_head("a", 0, max_bytes=0) == []

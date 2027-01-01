import pytest
from pyweb.filesystem import Storage

def test_matching_lines_output_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("a", "é\nabc\n".encode())
    predicate = lambda line: True
    expected = storage.matching_lines("a", predicate)
    budget = sum(len(line.encode("utf-8")) for _, line in expected)
    assert storage.matching_lines("a", predicate, max_bytes=budget) == expected
    with pytest.raises(ValueError, match="byte budget"):
        storage.matching_lines("a", predicate, max_bytes=budget-1)
    with pytest.raises(ValueError):
        storage.matching_lines("a", predicate, max_bytes=True)

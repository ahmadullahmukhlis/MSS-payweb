import pytest
from pyweb.filesystem import Storage


def test_blank_lines_count_towards_physical_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("records.jsonl", b"\n\n1\n")
    assert list(storage.iter_json_lines("records.jsonl", max_file_bytes=4)) == [1]
    with pytest.raises(ValueError, match="Storage file byte budget exceeded"):
        list(storage.iter_json_lines("records.jsonl", max_file_bytes=3))
    with pytest.raises(ValueError, match="Storage file byte budget exceeded"):
        list(storage.iter_lines("records.jsonl", max_file_bytes=0))

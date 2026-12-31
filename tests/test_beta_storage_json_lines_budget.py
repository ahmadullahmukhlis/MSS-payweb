import pytest
from pyweb.filesystem import Storage


def test_json_lines_aggregate_content_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("records.jsonl", b"1\n2\n3\n")
    assert list(storage.iter_json_lines("records.jsonl", max_bytes=3)) == [1, 2, 3]
    with pytest.raises(ValueError, match="JSON lines byte budget exceeded"):
        list(storage.iter_json_lines("records.jsonl", max_bytes=2))


def test_json_lines_depth_budget(tmp_path):
    storage = Storage(tmp_path)
    storage.put("records.jsonl", b'{"a":{"b":1}}\n')
    with pytest.raises(ValueError, match="JSON exceeds depth budget"):
        list(storage.iter_json_lines("records.jsonl", max_depth=1))
    assert list(storage.iter_json_lines("records.jsonl", max_depth=2)) == [{"a": {"b": 1}}]

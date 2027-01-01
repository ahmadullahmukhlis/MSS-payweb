import pytest
from pyweb.filesystem import Storage


def test_json_lines_write_limits_preserve_previous_file(tmp_path):
    storage = Storage(tmp_path)
    storage.put_json_lines("records.jsonl", [1, 2])
    with pytest.raises(ValueError, match="Too many records"):
        storage.put_json_lines("records.jsonl", [1, 2, 3], max_records=2)
    with pytest.raises(ValueError, match="Storage line exceeds budget"):
        storage.put_json_lines("records.jsonl", ["abc"], max_line_bytes=5)
    with pytest.raises(ValueError, match="JSON exceeds depth budget"):
        storage.put_json_lines("records.jsonl", [{"a": {"b": 1}}], max_depth=1)
    assert storage.get_json_lines("records.jsonl") == [1, 2]

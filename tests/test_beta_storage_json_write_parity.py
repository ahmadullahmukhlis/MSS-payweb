import pytest
from pyweb.filesystem import Storage


def test_invalid_json_write_preserves_previous_file(tmp_path):
    storage = Storage(tmp_path)
    storage.put_json("document.json", {"valid": True})
    with pytest.raises(ValueError, match="Expected JSON object keys"):
        storage.put_json("document.json", {1: "first", "1": "second"})
    with pytest.raises(ValueError, match="JSON exceeds depth budget"):
        storage.put_json("document.json", {"nested": {"too": "deep"}}, max_depth=1)
    assert storage.get_json("document.json") == {"valid": True}


def test_custom_json_depth_round_trip(tmp_path):
    storage = Storage(tmp_path)
    value = {"outer": {"inner": [1]}}
    storage.put_json("document.json", value, max_depth=3)
    assert storage.get_json("document.json", max_depth=3) == value

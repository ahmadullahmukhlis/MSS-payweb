import json
import pytest
from pyweb.filesystem import Storage

def test_atomic_json_file(tmp_path):
    storage=Storage(tmp_path)
    storage.put_json("data.json",{"message":"سلام"})
    assert json.loads(storage.get_text("data.json"))=={"message":"سلام"}
    with pytest.raises(ValueError):storage.put_json("data.json",{"value":float("nan")})
    assert json.loads(storage.get_text("data.json"))=={"message":"سلام"}
    with pytest.raises(ValueError):storage.put_json("data.json",{"value":"long"},max_bytes=2)
    assert json.loads(storage.get_text("data.json"))=={"message":"سلام"}

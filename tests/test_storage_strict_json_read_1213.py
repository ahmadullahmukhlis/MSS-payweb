import pytest
from pyweb.filesystem import Storage

def test_storage_json_read(tmp_path):
    storage=Storage(tmp_path)
    storage.put_json("data",{"value":"سلام"})
    assert storage.get_json("data")=={"value":"سلام"}
    for raw in (b'{"a":1,"a":2}',b'{"a":NaN}',b'{"a":1e999}'):
        storage.put("data",raw)
        with pytest.raises(ValueError):storage.get_json("data")
    with pytest.raises(ValueError):storage.get_json("data",max_bytes=1)

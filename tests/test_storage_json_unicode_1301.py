import pytest
from pyweb.filesystem import Storage

def test_local_json_unicode(tmp_path):
    storage=Storage(tmp_path)
    storage.put("data",br'{"name":"\ud800"}')
    with pytest.raises(ValueError):storage.get_json("data")
    storage.put("data",br'["\ud83d\ude00"]')
    assert storage.get_json("data")==["😀"]

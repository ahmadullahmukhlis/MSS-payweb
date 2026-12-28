from pyweb.filesystem import Storage
import pytest

def test_json_compare_exchange(tmp_path):
    disk=Storage(tmp_path)
    disk.put_json("a.json",{"n":1})
    assert not disk.compare_exchange_json("a.json",{"n":True},{"n":2})
    assert disk.compare_exchange_json("a.json",{"n":1},{"n":2})
    assert disk.get_json("a.json")=={"n":2}

def test_write_budget(tmp_path):
    disk=Storage(tmp_path)
    disk.put_json("a.json",1)
    with pytest.raises(ValueError):
        disk.compare_exchange_json("a.json",1,"a"*100,max_bytes=10)
    assert disk.get_json("a.json")==1

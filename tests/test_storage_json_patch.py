import pytest
from pyweb.filesystem import Storage

def test_patch_json(tmp_path):
    disk=Storage(tmp_path)
    disk.put_json("a.json",{"a":1,"b":[2]})
    assert disk.patch_json("a.json",[{"op":"add","path":"/b/-","value":3}])=={"a":1,"b":[2,3]}
    with pytest.raises(ValueError):
        disk.patch_json("a.json",[{"op":"replace","path":"/a","value":9},{"op":"test","path":"/a","value":1}])
    assert disk.get_json("a.json")=={"a":1,"b":[2,3]}

import pytest
from pyweb.filesystem import Storage

def test_transform(tmp_path):
    s=Storage(tmp_path)
    s.put_json("a.json",{"n":1})
    assert s.transform_json("a.json",lambda v:{"n":v["n"]+1})=={"n":2}
    assert s.get_json("a.json")=={"n":2}
    with pytest.raises(ValueError):
        s.transform_json("a.json",lambda v:"x"*100,max_bytes=20)
    assert s.get_json("a.json")=={"n":2}

def test_callback_failure(tmp_path):
    s=Storage(tmp_path)
    s.put_json("a.json",1)
    def fail(v):
        raise RuntimeError("failed")
    with pytest.raises(RuntimeError):
        s.transform_json("a.json",fail)
    assert s.get_json("a.json")==1

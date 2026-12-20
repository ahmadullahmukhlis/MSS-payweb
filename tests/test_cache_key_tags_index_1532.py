import pytest
from pyweb.cache_key_tags_index import TagIndex
def test_index():
    i=TagIndex()
    i.assign("a",["x","y"])
    i.assign("b",["x"])
    assert i.keys("x")==("a","b")
    i.assign("a",["z"])
    assert i.keys("y")==()
    assert i.invalidate("x")==("b",)
    assert i.keys("x")==()
    i.remove("a")
    assert i.keys("z")==()
    with pytest.raises(ValueError): i.assign("a","x")

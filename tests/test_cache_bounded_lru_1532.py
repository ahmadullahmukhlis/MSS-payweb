import pytest
from pyweb.cache_bounded_lru import BoundedLRU
def test_lru():
    c=BoundedLRU(2)
    assert c.put("a",1) is None
    c.put("b",2)
    assert c.get("a")==1
    assert c.put("c",3)==("b",2)
    assert c.get("b","missing")=="missing"
    assert c.delete("a") and len(c)==1
    with pytest.raises(ValueError): BoundedLRU(0)

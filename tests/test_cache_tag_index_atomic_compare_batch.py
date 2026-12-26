from pyweb.cache_key_tags_index import TagIndex
import pytest

def test_atomic_compare():
    index=TagIndex()
    index.assign("a",["old"])
    index.assign("b",["other"])
    assert not index.compare_and_assign_many({"a":["old"],"b":[]},{"a":["new"],"b":["new"]})
    assert index.tags("a")==("old",)
    assert index.compare_and_assign_many({"a":["old"],"b":["other"]},{"a":["new"],"b":[]})
    assert index.tags("a")==("new",) and index.tags("b")==()
    assert index.require_consistent() is index
    with pytest.raises(ValueError):index.compare_and_assign_many({"a":[]},{"b":[]})

from pyweb.cache_key_tags_index import TagIndex

def test_multi_tag_invalidation():
    index=TagIndex()
    index.assign("a",["orders","users"])
    index.assign("b",["users"])
    index.assign("c",["other"])
    assert index.invalidate_many(["orders","users"])==("a","b")
    assert index.keys("orders")==()
    assert index.keys("other")==("c",)

from pyweb.collections import LazyCollection

def test_lazy_unique_preserves_first_seen_order():
    visited=[]
    def source():
        for item in [{"id":1},{"id":1},{"id":2},{"id":3}]:
            visited.append(item["id"])
            yield item
    values=LazyCollection(source()).unique("id")
    assert visited==[]
    assert values.take(2).pluck("id").all()==[1,2]
    assert visited==[1,1,2]

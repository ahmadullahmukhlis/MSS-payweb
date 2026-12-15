from pyweb.collections import collect

def test_count_by_and_diff():
    items=collect([{"id":1},{"id":2},{"id":1}])
    assert items.count_by("id")=={1:2,2:1}
    assert items.diff([{"id":2}],key="id").all()==[{"id":1},{"id":1}]
    assert collect([]).count_by()=={}
    assert len(items)==3

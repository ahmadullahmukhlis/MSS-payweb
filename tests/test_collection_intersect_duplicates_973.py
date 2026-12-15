from pyweb.collections import collect

def test_intersection_and_duplicates():
    c=collect([1,2,1,3,2])
    assert c.intersect([2,1]).all()==[1,2,1,2]
    assert c.duplicates().all()==[1,2]
    assert c.all()==[1,2,1,3,2]
    assert collect([{"id":1},{"id":1}]).duplicates("id").all()==[{"id":1}]

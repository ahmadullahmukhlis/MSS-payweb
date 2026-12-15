from pyweb.collections import collect

def test_mode_preserves_ties_in_first_seen_order():
    assert collect([3,2,3,2,1]).mode().all()==[3,2]
    assert collect([]).mode().all()==[]
    assert collect([{"x":"a"},{"x":"b"},{"x":"a"}]).mode("x").all()==["a"]

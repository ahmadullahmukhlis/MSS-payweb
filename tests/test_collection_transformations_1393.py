from pyweb.collections import Collection

def test_intersperse():
    assert Collection([1,2]).intersperse(0).all()==[1,0,2]
    assert Collection([]).intersperse(0).all()==[]

def test_prepend():
    assert Collection([3]).prepend(1,2).all()==[1,2,3]

def test_append():
    original=Collection([1])
    assert original.append(2,3).all()==[1,2,3]
    assert original.all()==[1]

def test_take_last():
    assert Collection([1,2,3]).take_last(2).all()==[2,3]
    assert Collection([1]).take_last(0).all()==[]

def test_skip_last():
    assert Collection([1,2,3]).skip_last(2).all()==[1]
    assert Collection([1]).skip_last(0).all()==[1]

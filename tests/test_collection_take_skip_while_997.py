from pyweb.collections import collect,LazyCollection

def test_predicate_boundaries():
    c=collect([1,2,3,1])
    assert c.take_while(lambda x:x<3).all()==[1,2]
    assert c.skip_while(lambda x:x<3).all()==[3,1]
    assert LazyCollection([1,2,3,1]).take_while(lambda x:x<3).all()==[1,2]
    assert LazyCollection([1,2,3,1]).skip_while(lambda x:x<3).all()==[3,1]
    assert collect([]).take_while(bool).all()==[]

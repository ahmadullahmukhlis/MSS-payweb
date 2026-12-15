from pyweb.collections import collect,LazyCollection

def test_eager_callbacks_and_lazy_observation():
    c=collect([1,2,3]);seen=[]
    assert c.tap(lambda value:seen.append(value.count())) is c
    assert c.each(lambda value:False if value==2 else seen.append(value)) is c
    assert seen==[3,1]
    observed=[]
    lazy=LazyCollection(iter(range(10))).tap_each(observed.append).take(2)
    assert observed==[]
    assert lazy.all()==[0,1]
    assert observed==[0,1]

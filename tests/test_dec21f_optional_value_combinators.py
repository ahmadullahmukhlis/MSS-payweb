from pyweb.optional_value import OptionalValue

def test_sequence():
    o=OptionalValue(2)
    assert OptionalValue.sequence([o,OptionalValue(3)]).get()==(2,3)

def test_traverse():
    o=OptionalValue(2)
    assert OptionalValue.traverse([1,2],lambda x:OptionalValue(x*2)).get()==(2,4)

def test_first_present():
    o=OptionalValue(2)
    assert OptionalValue.first_present([OptionalValue(),o]) is o

def test_when():
    o=OptionalValue(2)
    assert OptionalValue.when(False,2).empty()

def test_or_compute():
    o=OptionalValue(2)
    assert OptionalValue().or_compute(lambda:3).get()==3

def test_filter_not():
    o=OptionalValue(2)
    assert o.filter_not(lambda x:x==2).empty()

def test_flatten():
    o=OptionalValue(2)
    assert OptionalValue(o).flatten() is o

def test_to_mapping():
    o=OptionalValue(2)
    assert o.to_mapping('a')=={'a':2}

def test_unzip():
    o=OptionalValue(2)
    assert OptionalValue((1,2)).unzip()[1].get()==2

def test_map_or():
    o=OptionalValue(2)
    assert o.map_or(0,lambda x:x+1)==3

from pyweb.attribute_casts import bounded_string,choice,strict_json_object,strict_json_array,tuple_of,compose,mapping_of,positive_integer,nonnegative_decimal,one_or_many

def test_bounded_string():
    assert bounded_string('abc',3)=='abc'

def test_choice():
    assert choice('a',['a','b'])=='a'

def test_strict_json_object():
    assert strict_json_object('{"a":1}')=={'a':1}

def test_strict_json_array():
    assert strict_json_array('[1]')==[1]

def test_tuple_of():
    assert tuple_of(['1','2'],int)==(1,2)

def test_compose():
    assert compose(str.strip,int)(' 2 ')==2

def test_mapping_of():
    assert mapping_of({'1':'2'},int,int)=={1:2}

def test_positive_integer():
    assert positive_integer('2')==2

def test_nonnegative_decimal():
    assert str(nonnegative_decimal('0.25'))=='0.25'

def test_one_or_many():
    assert one_or_many('2',int)==(2,)

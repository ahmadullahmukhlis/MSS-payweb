from pyweb.optional_value import OptionalValue

def test_or_value():
    v=OptionalValue(2)
    assert OptionalValue().or_value(3).get()==3

def test_or_optional():
    v=OptionalValue(2)
    assert OptionalValue().or_optional(v)==v

def test_zip():
    v=OptionalValue(2)
    assert v.zip(OptionalValue(3)).get()==(2,3)

def test_zip_with():
    v=OptionalValue(2)
    assert v.zip_with(OptionalValue(3),lambda a,b:a+b).get()==5

def test_match():
    v=OptionalValue(2)
    assert v.match(lambda x:x+1,lambda:0)==3

def test_exists():
    v=OptionalValue(2)
    assert v.exists(lambda x:x==2)

def test_forall():
    v=OptionalValue(2)
    assert OptionalValue().forall(lambda x:False)

def test_to_list():
    v=OptionalValue(2)
    assert v.to_list()==[2]

def test_path():
    v=OptionalValue(2)
    assert OptionalValue({'a':[2]}).path('a',0).get()==2

def test_require_with():
    v=OptionalValue(2)
    assert v.require_with(lambda:ValueError('missing'))==2

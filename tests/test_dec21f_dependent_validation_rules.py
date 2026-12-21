from pyweb.validation_dependent_fields import present,required_unless,required_with,required_with_all,required_without,required_without_all,prohibited_unless,same_field,different_field,confirmed_field

def test_present():
    assert present({'a':False},'a')

def test_required_unless():
    assert not required_unless({},'a','b',1)

def test_required_with():
    assert not required_with({'b':1},'a','b')

def test_required_with_all():
    assert required_with_all({'b':1},'a','b','c')

def test_required_without():
    assert not required_without({'b':1},'a','b','c')

def test_required_without_all():
    assert required_without_all({'b':1},'a','b','c')

def test_prohibited_unless():
    assert not prohibited_unless({'a':1},'a','b',2)

def test_same_field():
    assert not same_field({'a':1,'b':True},'a','b')

def test_different_field():
    assert different_field({'a':1,'b':2},'a','b')

def test_confirmed_field():
    assert confirmed_field({'password':'a','password_confirmation':'a'},'password')

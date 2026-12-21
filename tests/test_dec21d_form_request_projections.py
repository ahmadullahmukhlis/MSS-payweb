from pyweb.form_request import FormRequest

def test_validated_input():
    f=FormRequest({'name':'required|string'},authorize=lambda user,request:True)
    data={'name':'Ada'}
    assert f.validated_input(data) is not None

def test_validate_only():
    f=FormRequest({'name':'required|string'},authorize=lambda user,request:True)
    data={'name':'Ada'}
    assert f.validate_only(data,'name')==data

def test_validate_except():
    f=FormRequest({'name':'required|string'},authorize=lambda user,request:True)
    data={'name':'Ada'}
    assert f.validate_except(data,'name')=={}

def test_validation_result():
    f=FormRequest({'name':'required|string'},authorize=lambda user,request:True)
    data={'name':'Ada'}
    assert f.validation_result(data)['valid']

def test_validate_with():
    f=FormRequest({'name':'required|string'},authorize=lambda user,request:True)
    data={'name':'Ada'}
    assert f.validate_with(data,lambda value:value['name'])=='Ada'

def test_validate_field():
    f=FormRequest({'name':'required|string'},authorize=lambda user,request:True)
    data={'name':'Ada'}
    assert f.validate_field(data,'name')=='Ada'

def test_validate_or():
    f=FormRequest({'name':'required|string'},authorize=lambda user,request:True)
    data={'name':'Ada'}
    assert f.validate_or({},None) is None

def test_authorized_validation():
    f=FormRequest({'name':'required|string'},authorize=lambda user,request:True)
    data={'name':'Ada'}
    assert f.authorized_validation(None,None,data)==data

def test_dependency_only():
    f=FormRequest({'name':'required|string'},authorize=lambda user,request:True)
    data={'name':'Ada'}
    assert callable(f.dependency_only(lambda:None,'name'))

def test_dependency_except():
    f=FormRequest({'name':'required|string'},authorize=lambda user,request:True)
    data={'name':'Ada'}
    assert callable(f.dependency_except(lambda:None,'name'))

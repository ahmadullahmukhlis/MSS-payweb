from pyweb.blade_components import AttributeBag
import pytest

def test_all():
    bag=AttributeBag({'class':'a'})
    values=bag.all()
    values['class']='b'
    assert bag.all()=={'class':'a'}
def test_get():
    assert AttributeBag().get('id','default')=='default'
def test_has():
    assert AttributeBag({'id':'x'}).has('id')
def test_only():
    assert AttributeBag({'id':'x','class':'a'}).only('id').all()=={'id':'x'}
def test_except_keys():
    assert AttributeBag({'id':'x','class':'a'}).except_keys('id').all()=={'class':'a'}
def test_merge():
    assert AttributeBag({'class':'a b','id':'x'}).merge({'class':'c a','id':'y'}).all()=={'class':'c a b','id':'x'}
def test_with_value():
    assert AttributeBag().with_value('title','hello').get('title')=='hello'
def test_add_class():
    assert AttributeBag({'class':'a'}).add_class('a','b').get('class')=='a b'
def test_where_starts_with():
    assert AttributeBag({'data-id':'1','id':'x'}).where_starts_with('data-').all()=={'data-id':'1'}
def test_render():
    assert str(AttributeBag({'title':'<x>'}).render())=='title="&lt;x&gt;"'
def test_reject_active_attribute():
    with pytest.raises(ValueError): AttributeBag({'onclick':'alert(1)'})

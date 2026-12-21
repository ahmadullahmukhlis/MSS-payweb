from pyweb.nested_validation import NestedValidator,Object,Each,Field

def test_errors_for():
    validator=NestedValidator(Object({'items':Each(Object({'id':Field('integer')}))}))
    assert validator.errors_for({'items':[{'id':'bad'}]})=={'items.0.id':['Must be integer.']}

def test_passes():
    validator=NestedValidator(Object({'items':Each(Object({'id':Field('integer')}))}))
    assert validator.passes({'items':[{'id':1}]})

def test_fails():
    validator=NestedValidator(Object({'items':Each(Object({'id':Field('integer')}))}))
    assert validator.fails({'items':[{'id':'bad'}]})

def test_validate_or():
    validator=NestedValidator(Object({'items':Each(Object({'id':Field('integer')}))}))
    assert validator.validate_or({'items':None},False) is False

def test_result():
    validator=NestedValidator(Object({'items':Each(Object({'id':Field('integer')}))}))
    assert validator.result({'items':[{'id':1}]})=={'valid':True,'data':{'items':[{'id':1}]},'errors':{}}

def test_schema_catalog():
    validator=NestedValidator(Object({'items':Each(Object({'id':Field('integer')}))}))
    assert validator.schema_catalog()['items']['kind']=='array'

def test_field_paths():
    validator=NestedValidator(Object({'items':Each(Object({'id':Field('integer')}))}))
    assert validator.field_paths()==('items.*.id',)

def test_required_paths():
    validator=NestedValidator(Object({'items':Each(Object({'id':Field('integer')}))}))
    assert validator.required_paths()==('items','items.*','items.*.id')

def test_nullable_paths():
    validator=NestedValidator(Object({'items':Each(Object({'id':Field('integer')}))}))
    assert validator.nullable_paths()==()

def test_has_path():
    validator=NestedValidator(Object({'items':Each(Object({'id':Field('integer')}))}))
    assert validator.has_path('items.*.id') and not validator.has_path('items.0.id')

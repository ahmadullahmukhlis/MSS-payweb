import pytest
from fastapi.testclient import TestClient
from pyweb import Application
from pyweb.validation import Rule,ValidationError
from pyweb.nested_validation import Field,Object,Each,NestedValidator


def schema(**options):
    return NestedValidator(Object({
        'customer':Object({'email':Field('email'),'note':Field('string',required=False,nullable=True)}),
        'items':Each(Object({'sku':Field('string|min:1'),'quantity':Field('integer|min:1')}),min_items=1,max_items=5)
    }),**options)


def test_nested_projection_and_optional_fields():
    data={'customer':{'email':'a@example.org','note':None},'items':[{'sku':'A','quantity':2}]}
    assert schema().validate(data)==data
    del data['customer']['note']
    assert schema().validate(data)==data


def test_indexed_errors_and_wildcard_messages():
    data={'customer':{'email':'private-invalid'},'items':[{'sku':'A','quantity':0},{'quantity':True}]}
    with pytest.raises(ValidationError) as exc:
        schema(messages={'items.*.quantity':'Choose a positive integer.'}).validate(data)
    assert exc.value.errors=={'customer.email':['Must be an email address.'],
        'items.0.quantity':['Choose a positive integer.'],'items.1.sku':['Field is required.'],
        'items.1.quantity':['Choose a positive integer.']}
    assert 'private-invalid' not in str(exc.value.errors)


def test_unknown_fields_and_explicit_projection():
    validator=NestedValidator(Object({'item':Object({'name':Field('string')},reject_unknown=False)}))
    assert validator.validate({'item':{'name':'visible','admin':True}})=={'item':{'name':'visible'}}
    with pytest.raises(ValidationError) as exc:
        validator.validate({'item':{'name':'visible'},'private-user-key':True})
    assert exc.value.errors=={'_payload':['Unknown fields are not allowed.']}


def test_arrays_custom_rules_and_complexity():
    v=NestedValidator(Object({'values':Each(Field([Rule(lambda v,_:v==7,'Expected seven.')]),max_items=5)}),max_nodes=4)
    assert v.validate({'values':[7,7]})=={'values':[7,7]}
    with pytest.raises(ValidationError,match='Request validation failed') as exc:v.validate({'values':[7,7,7]})
    assert exc.value.errors=={'_payload':['Validation complexity limit exceeded.']}
    with pytest.raises(ValidationError):v.validate({'values':[7]*6})
    with pytest.raises(ValidationError):v.validate({'values':'not-array'})


def test_schema_configuration():
    for node in (Object({'bad.key':Field('string')}),Object({'items':Each(Field('integer'),max_items=1001)}),
                 Object({'x':Field('required|string')})):
        with pytest.raises(ValueError):NestedValidator(node)


def test_http_validation():
    app=Application()
    v=schema()
    @app.post('/orders')
    def create(data:dict):return v.validate_http(data)
    with TestClient(app) as client:
        invalid=client.post('/orders',json={'customer':{'email':'not-valid'},'items':[]})
        assert invalid.status_code==422
        assert set(invalid.json()['detail']['errors'])=={'customer.email','items'}
        valid={'customer':{'email':'a@example.org'},'items':[{'sku':'A','quantity':1}]}
        assert client.post('/orders',json=valid).json()==valid

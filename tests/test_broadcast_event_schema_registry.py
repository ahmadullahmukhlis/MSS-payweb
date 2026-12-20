import pytest
from pyweb.broadcast_event_schema_registry import EventSchemas
def run(payload,event='updated',**kw):
    return EventSchemas({'updated':{'id':int,'name':str}},**kw).publish(lambda *a:a,'private.1',event,payload)

def test_valid_payload():
    assert run({'id':1,'name':'A'})[1]['data']=={'id':1,'name':'A'}

def test_channel():
    assert run({'id':1,'name':'A'})[0]=='private.1'

def test_event():
    assert run({'id':1,'name':'A'})[1]['event']=='updated'

def test_missing_field():
    with pytest.raises(ValueError): run({'id':1})

def test_extra_field():
    with pytest.raises(ValueError): run({'id':1,'name':'A','secret':'x'})

def test_wrong_type():
    with pytest.raises(ValueError): run({'id':'1','name':'A'})

def test_boolean_not_integer():
    with pytest.raises(ValueError): run({'id':True,'name':'A'})

def test_unknown_event():
    with pytest.raises(ValueError): run({'id':1,'name':'A'},event='other')

def test_byte_budget():
    with pytest.raises(ValueError): run({'id':1,'name':'A'},max_bytes=5)

def test_invalid_schema():
    with pytest.raises(ValueError): EventSchemas({'x':{'data':dict}})

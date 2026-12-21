from pyweb.broadcast_event_schema_registry import EventSchemas
import pytest
r=EventSchemas({'order':{'id':int,'status':str},'ping':{}})

def test_event_count():
    assert r.event_count()==2

def test_field_count():
    assert r.field_count('order')==2

def test_missing_fields():
    assert r.missing_fields('order',{'id':1})==('status',)

def test_unexpected_fields():
    assert r.unexpected_fields('order',{'extra':1})==('extra',)

def test_field_type_errors():
    assert r.field_type_errors('order',{'id':True})==('id',)

def test_payload_report():
    assert r.payload_report('order',{'id':1,'status':'ok'})['valid']

def test_schema_changes():
    assert r.schema_changes(r.with_schema('new',{}))['added']==('new',)

def test_require_events():
    assert r.require_events(['ping'])==('ping',)

def test_select_schemas():
    assert r.select_schemas(['ping']).names()==('ping',)

def test_payload_size():
    assert r.payload_size('ping',{})>0

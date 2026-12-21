from pyweb import deployment_typed_config_file as m
import pytest
fields={'port':m.ConfigField(int),'debug':m.ConfigField(bool,False)}
data={'port':80}

def test_validate_fields():
    assert m.validate_fields(fields)==fields

def test_required_fields():
    assert m.required_fields(fields)==('port',)

def test_optional_fields():
    assert m.optional_fields(fields)==('debug',)

def test_typed_value_valid():
    assert not m.typed_value_valid(True,fields['port'])

def test_typed_config_report():
    assert m.typed_config_report(data,fields)['ready']

def test_require_typed_values():
    assert m.require_typed_values(data,fields)==data

def test_typed_config_defaults():
    assert m.typed_config_defaults(data,fields,{'debug':False})=={'port':80,'debug':False}

def test_typed_schema_changes():
    assert m.typed_schema_changes(fields,{'port':fields['port']})['removed']==('debug',)

def test_typed_schema_document():
    assert m.typed_schema_document(fields)['port']=={'kind':'int','required':True}

def test_typed_schema_from_document():
    assert m.typed_schema_from_document(m.typed_schema_document(fields))==fields

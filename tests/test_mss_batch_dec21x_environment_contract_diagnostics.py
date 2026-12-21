from pyweb import deployment_environment_variable_contract as m
import pytest
s={'PORT':('integer',True),'DEBUG':('boolean',False)}
e={'PORT':'80','SECRET':'hidden'}

def test_optional_names():
    assert m.optional_names(s)==('DEBUG',)

def test_environment_missing():
    assert m.environment_missing({},s)==('PORT',)

def test_environment_invalid():
    assert m.environment_invalid({'PORT':'no'},s)==('PORT',)

def test_environment_present():
    assert m.environment_present(e,s)==('PORT',)

def test_environment_schema_digest():
    assert len(m.environment_schema_digest(s))==64

def test_environment_schema_select():
    assert m.environment_schema_select(s,['PORT'])=={'PORT':s['PORT']}

def test_environment_with_defaults():
    assert m.environment_with_defaults(e,s,{'DEBUG':'false'})=={'PORT':80,'DEBUG':False}

def test_environment_readiness_fleet():
    assert m.environment_readiness_fleet({'a':e},s)['a']['ready']

def test_environment_require_fleet():
    assert m.environment_require_fleet({'a':e},s)['a']['ready']

def test_environment_schema_compatible():
    assert m.environment_schema_compatible(s,{**s,'HOST':('string',False)})

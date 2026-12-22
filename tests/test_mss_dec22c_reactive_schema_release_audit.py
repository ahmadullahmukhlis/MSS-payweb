from pyweb import reactive_component_input_schema_audit as m
from pydantic import BaseModel,ConfigDict
from types import SimpleNamespace
import pytest
class Strict(BaseModel):
    model_config=ConfigDict(extra='forbid')
    value:int
class Loose(BaseModel):
    value:int
def components(schema=Strict):return SimpleNamespace(components={'a':(None,None,{'save':(schema,lambda:None)})})

def test_action_schema_inventory():
    assert m.action_schema_inventory(components())=={('a','save'):Strict}

def test_action_schema_report():
    assert m.action_schema_report(components())[('a','save')]['required']==('value',)

def test_action_schema_validate_input():
    assert m.action_schema_validate_input(components(),'a','save',{'value':1}).value==1

def test_action_schema_documents():
    assert m.action_schema_documents(components())[0]['schema']['additionalProperties'] is False

def test_action_schema_digest():
    assert len(m.action_schema_digest(components()))==64

def test_action_schema_changes():
    assert m.action_schema_changes(components(),components(Loose))['changed']==(('a','save'),)

def test_action_schema_require_unchanged():
    assert m.action_schema_require_unchanged(components(),components())['changed']==()

def test_action_schema_require_fields():
    assert m.action_schema_require_fields(components(),'a','save',['value'])['strict']

def test_action_schema_release_gate():
    assert m.action_schema_release_gate(components(),m.action_schema_digest(components()))[('a','save')]['strict']

def test_action_schema_authorized_input():
    assert m.action_schema_authorized_input(components(),'a','save',{'value':1},actor=1,authorize=lambda *v:True).value==1


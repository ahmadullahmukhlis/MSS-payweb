import pytest
from unittest.mock import Mock
from pydantic import BaseModel,ConfigDict
from pyweb import ai_agent_principal_tool_registry as m
class Input(BaseModel):
    model_config=ConfigDict(extra='forbid')
    number:int
def registry():
    tool=m.AgentTool(Input,lambda data:data.number,lambda *args:True)
    return m.AgentRegistry(Mock(complete=lambda messages:'{}'),{'read':tool},lambda principal,name:principal=='allowed')

def test_registry_names():
    assert m.registry_names(registry())==('read',)

def test_registry_selection():
    with pytest.raises(ValueError):m.registry_selection(registry(),['unknown'])

def test_registry_allowed():
    assert m.registry_allowed(registry(),'allowed')==('read',)

def test_registry_require_tools():
    with pytest.raises(PermissionError):m.registry_require_tools(registry(),'denied',['read'])

def test_registry_rechecked_tool():
    r=registry();tool=m.registry_rechecked_tool(r,'allowed','read');r.authorize=lambda *a:False
    with pytest.raises(PermissionError):tool.invoke({'number':1},'allowed')

def test_registry_agent():
    assert m.registry_agent(registry(),'denied').tool_names()==()

def test_registry_catalog():
    assert 'read' in m.registry_catalog(registry(),'allowed')

def test_registry_run_selected():
    with pytest.raises(PermissionError):m.registry_run_selected(registry(),'denied','q',names=['read'])

def test_registry_invoke():
    assert m.registry_invoke(registry(),'allowed','read',{'number':7})==7

def test_registry_restrict():
    assert m.registry_names(m.registry_restrict(registry(),[]))==()

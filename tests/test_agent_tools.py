import pytest
from pydantic import BaseModel, ConfigDict
from pyweb.agents import Agent
from pyweb.agent_tools import AgentTool


class Input(BaseModel):
    model_config=ConfigDict(extra='forbid')
    id:int


class Provider:
    def __init__(self,answers):self.answers=iter(answers);self.messages=[]
    def complete(self,messages):
        self.messages.append(list(messages))
        return next(self.answers)


def test_typed_tool_and_schema():
    provider=Provider(['{"tool":"lookup","arguments":{"id":4}}','{"answer":"done"}'])
    calls=[]
    tool=AgentTool(Input,lambda data:calls.append(data.id) or {'result':data.id},'Read a public record')
    assert Agent(provider,{'lookup':tool},require_typed=True).run('find')=='done'
    assert calls==[4]
    assert 'parameters' in provider.messages[0][0]['content']
    assert 'Untrusted tool output' in provider.messages[1][-1]['content']


@pytest.mark.parametrize('raw',[
    '{"tool":"lookup","arguments":{"id":"4"}}',
    '{"tool":"lookup","arguments":{"id":4,"admin":true}}',
    '{"tool":"lookup","arguments":{"id":4,"id":5}}',
    '{"tool":"lookup","arguments":{"id":NaN}}',
])
def test_invalid_model_arguments_not_executed(raw):
    calls=[]
    tool=AgentTool(Input,lambda data:calls.append(data),'Read a record')
    with pytest.raises(ValueError):
        Agent(Provider([raw]),{'lookup':tool}).run('find')
    assert calls==[]


def test_authorization_and_legacy_mode():
    calls=[]
    tool=AgentTool(Input,lambda data:calls.append(data),'Read a record')
    raw='{"tool":"lookup","arguments":{"id":4}}'
    with pytest.raises(PermissionError):
        Agent(Provider([raw]),{'lookup':tool},authorize_tool=lambda name,args:False).run('find')
    assert calls==[]
    with pytest.raises(TypeError):Agent(Provider([]),{'lookup':lambda id:id},require_typed=True)
    assert Agent(Provider([raw,'{"answer":"ok"}']),{'lookup':lambda id:id}).run('find')=='ok'


def test_reject_output_instead_of_partial_json():
    raw='{"tool":"lookup","arguments":{"id":4}}'
    for output in ('x'*12001,object(),float('nan')):
        tool=AgentTool(Input,lambda data:output,'Read a record')
        with pytest.raises(ValueError):
            Agent(Provider([raw]),{'lookup':tool}).run('find')


def test_schema_requires_explicit_fields():
    class Bad(BaseModel):id:int
    with pytest.raises(ValueError):AgentTool(Bad,lambda data:None,'Read')

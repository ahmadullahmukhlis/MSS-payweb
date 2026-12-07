import pytest
from pydantic import BaseModel, ConfigDict
from pyweb.agents import Agent, AgentTool


class Lookup(BaseModel):
    model_config=ConfigDict(extra='forbid')
    record_id:int


class Provider:
    def __init__(self,*responses):
        self.responses=iter(responses)
        self.messages=[]
    def complete(self,messages):
        self.messages.append(list(messages))
        return next(self.responses)


def test_typed_tool_and_trusted_context():
    seen=[]
    tool=AgentTool(Lookup,lambda data:seen.append(data.record_id) or {'name':'public'},
                   lambda context,data:context=={'allowed':data.record_id},'Look up a public record')
    provider=Provider('{"tool":"lookup","arguments":{"record_id":7}}','{"answer":"found"}')
    agent=Agent(provider,{'lookup':tool})
    assert agent.run('Find record',context={'allowed':7})=='found'
    assert seen==[7]
    assert 'record_id' in provider.messages[0][0]['content']
    assert 'Untrusted tool output:' in provider.messages[1][-1]['content']
    assert '"allowed"' not in str(provider.messages)


@pytest.mark.parametrize('raw',[
    '{"tool":"lookup","arguments":{"record_id":"7"}}',
    '{"tool":"lookup","arguments":{"record_id":7,"admin":true}}',
    '{"tool":"lookup","tool":"lookup","arguments":{"record_id":7}}',
    '{"tool":"lookup","arguments":{"record_id":NaN}}',
])
def test_invalid_model_arguments_never_call_tool(raw):
    seen=[]
    tool=AgentTool(Lookup,lambda data:seen.append(data),lambda c,d:True)
    with pytest.raises(ValueError):Agent(Provider(raw),{'lookup':tool}).run('Question')
    assert seen==[]


def test_authorization_uses_server_context():
    seen=[]
    tool=AgentTool(Lookup,lambda data:seen.append(data),lambda c,d:c==d.record_id)
    with pytest.raises(PermissionError):
        Agent(Provider('{"tool":"lookup","arguments":{"record_id":7}}'),{'lookup':tool}).run('Question',context=8)
    assert seen==[]


def test_bounded_output_and_question():
    tool=AgentTool(Lookup,lambda data:'é'*100,lambda c,d:True)
    provider=Provider('{"tool":"lookup","arguments":{"record_id":7}}')
    agent=Agent(provider,{'lookup':tool},max_tool_bytes=128)
    with pytest.raises(ValueError,match='question'):agent.run('x'*8001)
    assert not provider.messages
    with pytest.raises(ValueError,match='output budget'):agent.run('Question')
    assert len(provider.messages)==1


def test_legacy_callable_and_schema_configuration():
    assert Agent(Provider('{"tool":"get","arguments":{"id":1}}','{"answer":"ok"}'),
                 {'get':lambda id:id}).run('Question')=='ok'
    class OpenInput(BaseModel):
        value:int
    with pytest.raises(ValueError):
        AgentTool(OpenInput,lambda data:None,lambda c,d:True)


def test_typed_only_mode_and_nested_duplicate_keys():
    with pytest.raises(TypeError):
        Agent(Provider(),{'lookup':lambda id:id},require_typed=True)
    seen=[]
    tool=AgentTool(Lookup,lambda data:seen.append(data),lambda context,data:True)
    agent=Agent(Provider('{"tool":"lookup","arguments":{"record_id":1,"record_id":2}}'),{'lookup':tool},require_typed=True)
    with pytest.raises(ValueError):agent.run('Question')
    assert seen==[]
    assert Agent(Provider('{"answer":"ok"}'),{'lookup':tool},require_typed=True).run('Question')=='ok'


def test_typed_tool_rejects_non_json_output():
    for output in (object(),float('nan')):
        tool=AgentTool(Lookup,lambda data:output,lambda context,data:True)
        with pytest.raises(ValueError):
            Agent(Provider('{"tool":"lookup","arguments":{"record_id":1}}'),{'lookup':tool},require_typed=True).run('Question')

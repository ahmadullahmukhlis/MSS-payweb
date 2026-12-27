import pytest
from pyweb.agent_tools import Agent

class Provider:
    def __init__(self): self.calls=0
    def complete(self,messages):
        self.calls+=1
        return '{"tool":"read","arguments":{}}' if self.calls==1 else '{"answer":"secret"}'

def test_events_exclude_payloads():
    events=[]
    assert Agent(Provider(),{"read":lambda:"private"}).run("question",observer=events.append)=="secret"
    assert [e["event"] for e in events]==["model_request","tool_request","tool_result","model_request","answer"]
    assert all("secret" not in str(e) and "private" not in str(e) for e in events)

def test_step_limit():
    events=[]
    with pytest.raises(RuntimeError): Agent(Provider(),{"read":lambda:1},max_steps=1).run("q",observer=events.append)
    assert events[-1]["event"]=="step_limit"

def test_observer_validation():
    with pytest.raises(TypeError): Agent(Provider()).run("q",observer=1)
    async def observer(event): pass
    with pytest.raises(TypeError): Agent(Provider()).run("q",observer=observer)

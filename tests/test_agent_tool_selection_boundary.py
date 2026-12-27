import json
import pytest
from pyweb.agent_tools import Agent

class Provider:
    def complete(self,messages): return '{"answer":"ok"}'

def test_catalog_selection():
    agent=Agent(Provider(),{"read":lambda:1,"other":lambda:2})
    assert set(json.loads(agent.schema_catalog_for(["read"])))=={"read"}
    with pytest.raises(ValueError): agent.tool_schema(None)
    with pytest.raises(LookupError): agent.schema_catalog_for(["missing"])
    with pytest.raises(ValueError): agent.schema_catalog_for(["read"],max_bytes=True)
    with pytest.raises(ValueError): agent.schema_catalog_for(["read"],max_bytes=2)
    with pytest.raises(TypeError): agent.require_typed_tools(["read"])

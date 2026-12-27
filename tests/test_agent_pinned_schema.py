import pytest
from pyweb.agent_tools import Agent
class P:
    def complete(self,m):return '{"answer":"ok"}'
def test_schema_pin():
    a=Agent(P())
    assert a.require_schema_fingerprint([],a.schema_fingerprint([]))
    with pytest.raises(PermissionError):a.require_schema_fingerprint([],"0"*64)
    with pytest.raises(ValueError):a.require_schema_fingerprint([],"bad")

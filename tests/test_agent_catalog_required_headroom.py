import pytest
from pyweb.agent_tools import Agent
class P:
    def complete(self,messages):raise AssertionError("Unexpected invocation")
def test_headroom():
    a=Agent(P())
    assert a.require_catalog_headroom(0)==a.catalog_headroom()
    with pytest.raises(ValueError):a.require_catalog_headroom(True)
    with pytest.raises(ValueError):a.require_catalog_headroom(a.max_context_bytes+1)

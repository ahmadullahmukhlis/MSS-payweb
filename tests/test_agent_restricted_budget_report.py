import pytest
from pyweb.agent_tools import Agent
class P:
    def complete(self,messages):raise AssertionError("Unexpected provider invocation")
def test_budget_report():
    a=Agent(P())
    report=a.selected_budget_report([])
    assert not report["tools"]
    assert report["catalog_bytes"]>=0
    with pytest.raises(ValueError):a.selected_budget_report([],unknown=1)

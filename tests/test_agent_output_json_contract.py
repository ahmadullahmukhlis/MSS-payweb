from unittest.mock import Mock
import pytest
from pyweb.persistent_agent_runs import AgentRuns

@pytest.mark.parametrize("output",[object(),{"x":float("nan")},{("key",):1}])
def test_invalid_output_never_writes(output):
    runs=AgentRuns(Mock())
    with pytest.raises(ValueError,match="Invalid agent output"):
        runs.finish("owner","a"*32,output)
    runs.db.transaction.assert_not_called()

def test_cyclic_output_rejected():
    runs=AgentRuns(Mock())
    output=[];output.append(output)
    with pytest.raises(ValueError,match="Invalid agent output"):
        runs.finish("owner","a"*32,output)
    runs.db.transaction.assert_not_called()

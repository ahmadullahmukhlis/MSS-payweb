from unittest.mock import Mock
import pytest
from pyweb.agent_run_inventory import run_page
from pyweb.persistent_agent_runs import AgentRuns

@pytest.mark.parametrize("cutoff",[True,-1,2**63,"1"])
def test_bad_cutoff_fails_before_transaction(cutoff):
    runs=object.__new__(AgentRuns)
    runs.db=Mock()
    with pytest.raises(ValueError,match="Invalid updated cutoff"):
        run_page(runs,"owner",updated_since=cutoff)
    runs.db.transaction.assert_not_called()

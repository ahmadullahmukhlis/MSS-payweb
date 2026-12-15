import pytest
from unittest.mock import MagicMock
from pyweb.persistent_agent_runs import AgentRuns
from pyweb.agent_run_inventory import delete_terminal_runs

def test_batch_delete_uses_owner_terminal_and_identity_predicates():
    runs=object.__new__(AgentRuns)
    runs.db=MagicMock()
    session=runs.db.transaction.return_value.__enter__.return_value
    session.execute.return_value.rowcount=1
    ids=["a"*32,"b"*32]
    assert delete_terminal_runs(runs,"owner",ids)==1
    stmt=session.execute.call_args.args[0]
    params=list(stmt.compile().params.values())
    assert "owner" in params and ids in params and ["completed","failed"] in params
    with pytest.raises(ValueError):delete_terminal_runs(runs,"owner",[ids[0],ids[0]])
    assert session.execute.call_count==1

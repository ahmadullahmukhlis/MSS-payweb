import pytest
from pyweb.queue_job_state_transitions import allowed_transitions,is_terminal,TRANSITIONS

def test_transition_inventory():
    assert allowed_transitions("pending")==frozenset({"running","cancelled"})
    assert is_terminal("succeeded")
    assert not is_terminal("failed")
    with pytest.raises(TypeError):TRANSITIONS["pending"]=frozenset()

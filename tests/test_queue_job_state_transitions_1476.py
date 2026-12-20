import pytest
from pyweb.queue_job_state_transitions import can_transition,transition
def test_transitions():
    assert transition("pending","running")=="running"
    assert transition("running","succeeded")=="succeeded"
    assert transition("failed","pending")=="pending"
    assert not can_transition("succeeded","running")
    with pytest.raises(ValueError): transition("pending","succeeded")
    with pytest.raises(ValueError): can_transition("unknown","pending")

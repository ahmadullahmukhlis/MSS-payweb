import pytest
from pyweb.auth_session_inventory import session_capacity_admission

def test_batch_capacity():
    assert session_capacity_admission({"active":2},4,requested=2)["admitted"]
    result=session_capacity_admission({"active":3},4,requested=2)
    assert not result["admitted"] and result["deficit"]==1
    assert not session_capacity_admission({"active":5},4)["admitted"]
    with pytest.raises(ValueError):session_capacity_admission({"active":0},4,requested=True)

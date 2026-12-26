import pytest
from pydantic import ValidationError
from pyweb.horizon_redis_review import Selection,SchedulePlan,TransitionPlan

def test_unique_selection():
    identity="a"*32
    assert Selection(identities=[identity]).identities==[identity]
    for rows in (["invalid"],[identity,identity]):
        with pytest.raises(ValidationError):Selection(identities=rows)
    schedule={"id":identity,"expected_ms":1,"available_ms":2}
    with pytest.raises(ValidationError):SchedulePlan(changes=[schedule,schedule])
    transition={"id":identity,"action":"retry","expected_attempt":1}
    with pytest.raises(ValidationError):TransitionPlan(changes=[transition,transition])

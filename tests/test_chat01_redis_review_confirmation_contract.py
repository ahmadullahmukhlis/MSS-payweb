import pytest
from pydantic import ValidationError
from pyweb.horizon_redis_review import TransitionRow
@pytest.mark.parametrize("action,attempt,delay",[("cancel",0,1),("retry",0,0)])
def test_invalid_action(action,attempt,delay):
    with pytest.raises(ValidationError):TransitionRow(id="a"*32,action=action,expected_attempt=attempt,delay=delay)

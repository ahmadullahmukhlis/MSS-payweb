import pytest
from pyweb.horizon_batch_retry import retry_schedule,retry_expected_attempts
def test_delay():
    assert retry_schedule(100,30)==130
@pytest.mark.parametrize("name,attempts",[("",1),("x",2**31)])
def test_preconditions(name,attempts):
    with pytest.raises(ValueError):retry_expected_attempts([{"id":1,"name":name,"attempts":attempts}])

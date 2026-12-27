import pytest
from pyweb.horizon_delivery import alert_state_staleness
@pytest.mark.parametrize("now,age",[(2**63,1),(1,2**63)])
def test_clock_budget(now,age):
    with pytest.raises(ValueError):alert_state_staleness([],now=now,maximum_age=age)

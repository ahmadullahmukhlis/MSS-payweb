import pytest
from pyweb.pulse import Pulse

@pytest.mark.parametrize("options", [{"route":[]},{"method":"get"},{"min_status":99},{"max_status":600},{"min_status":500,"max_status":400},{"order_by":"bad"},{"now":2**63}])
def test_invalid_options(options):
    with pytest.raises(ValueError):
        Pulse(None).requests(**options)

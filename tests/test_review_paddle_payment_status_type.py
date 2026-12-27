import pytest
from pyweb.paddle_payments import Payments

@pytest.mark.parametrize("status",[{},[],True])
def test_invalid_status(status):
    with pytest.raises(ValueError):Payments(None,b"secret").page("ctm_"+"a"*26,status=status)

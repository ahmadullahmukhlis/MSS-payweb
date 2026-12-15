import pytest
from unittest.mock import Mock
from pyweb.query_extensions import offset

@pytest.mark.parametrize("amount",[True,-1,2**63,1.5])
def test_invalid_offset(amount):
    q=Mock()
    with pytest.raises(ValueError):offset(q,amount)
    q._new.assert_not_called()
